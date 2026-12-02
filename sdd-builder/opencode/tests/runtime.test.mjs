import { test } from 'node:test';
import assert from 'node:assert/strict';
import { registerDispatch, acquire, summarizeContext } from '../dist/runtime.js';
import { randomUUID } from 'node:crypto';
function harness(overrides = {}) {
  const tools = new Map(), calls = [];
  const ctx = {
    tool: { transform: async f => f({ add: t => tools.set(t.name, t) }) },
    model: { list: async () => ({ data: [{ providerID: 'p', id: 'm' }] }), default: async () => ({ data: { providerID: 'p', id: 'm' } }) },
    permission: { assert: async x => calls.push(['permission', x]) },
    session: { get: async ({ sessionID }) => ({ id: sessionID, model: { providerID: 'p', id: 'm' }, outcome: 'succeeded', location: { directory: process.cwd() } }), create: async x => { calls.push(['create', x]); return { id: 'child' }; }, prompt: async x => calls.push(['prompt', x]), wait: async () => {}, context: async () => ['evidências'], interrupt: async x => calls.push(['interrupt', x]), ...overrides },
  };
  return { ctx, tools, calls };
}
const input = { agent: 'sdd-python-specialist', directory: process.cwd(), model: 'p/m', packet: 'somente esta unidade' };
const context = () => ({ sessionID: 'parent', agent: 'sdd-builder', signal: new AbortController().signal });
test('sessão isolada recebe pacote mínimo e modelo explícito, sem copiar histórico', async () => {
  const h = harness({ get: async ({ sessionID }) => ({ id: sessionID, model: { providerID: 'p', id: sessionID === 'parent' ? 'parent' : 'm' }, outcome: 'succeeded', location: { directory: process.cwd() } }) });
  await registerDispatch(h.ctx);
  const result = JSON.parse((await h.tools.get('sdd_dispatch').execute(input, context())).content);
  assert.equal(result.outcome, 'succeeded'); assert.equal(result.requestedModel, 'p/m');
  const created = h.calls.find(c => c[0] === 'create')[1];
  assert.equal(created.parentID, 'parent'); assert.deepEqual(created.model, { providerID: 'p', id: 'm' });
  assert.equal(created.permissions.find(x => x.action === 'edit').effect, 'deny');
  assert.equal(h.calls.find(c => c[0] === 'prompt')[1].text, input.packet);
});
test('modelo inexistente não cria sessão e não aplica fallback', async () => {
  const h = harness(); await registerDispatch(h.ctx);
  await assert.rejects(h.tools.get('sdd_dispatch').execute({ ...input, model: 'inexistente' }, context()), /não disponível/);
  assert.ok(!h.calls.some(c => c[0] === 'create'));
});
test('modelo omitido ou inherit herda o pai sem consultar catálogo nem modelo padrão', async () => {
  for (const model of [undefined, 'inherit']) {
    const h = harness({ get: async ({ sessionID }) => ({ id: sessionID, model: { providerID: 'p', id: 'parent' }, outcome: 'succeeded', location: { directory: process.cwd() } }) });
    h.ctx.model.list = async () => { throw new Error('Catálogo não é necessário para herança.'); };
    h.ctx.model.default = async () => { throw new Error('O pai já informa o modelo.'); };
    await registerDispatch(h.ctx);
    const tool = h.tools.get('sdd_dispatch');
    assert.ok(!tool.input.required.includes('model'));
    const { model: _model, ...withoutModel } = input;
    const request = model === undefined ? withoutModel : { ...withoutModel, model };
    const result = JSON.parse((await tool.execute(request, context())).content);
    const created = h.calls.find(c => c[0] === 'create')[1];
    assert.deepEqual(created.model, { providerID: 'p', id: 'parent' });
    assert.equal(created.metadata.requestedModel, 'inherit');
    assert.equal(result.requestedModel, 'inherit');
    assert.deepEqual(result.resolvedModel, created.model);
    assert.deepEqual(result.effectiveModel, created.model);
  }
});
test('sem modelo no pai, herança usa o padrão do host e preserva o efetivo informado', async () => {
  const h = harness({ get: async ({ sessionID }) => ({ id: sessionID, model: sessionID === 'child' ? { providerID: 'p', id: 'effective' } : undefined, outcome: 'succeeded', location: { directory: process.cwd() } }) });
  h.ctx.model.list = async () => { throw new Error('Catálogo não é necessário para herança.'); };
  await registerDispatch(h.ctx);
  const result = JSON.parse((await h.tools.get('sdd_dispatch').execute({ ...input, model: 'inherit' }, context())).content);
  assert.deepEqual(result.resolvedModel, { providerID: 'p', id: 'm' });
  assert.deepEqual(result.effectiveModel, { providerID: 'p', id: 'effective' });
});
test('herança sem modelo no pai nem padrão do host bloqueia antes de criar sessão', async () => {
  const h = harness({ get: async () => ({ location: { directory: process.cwd() } }) });
  h.ctx.model.default = async () => ({ data: undefined });
  await registerDispatch(h.ctx);
  await assert.rejects(h.tools.get('sdd_dispatch').execute({ ...input, model: 'inherit' }, context()), /Modelo herdado indisponível/);
  assert.ok(!h.calls.some(c => c[0] === 'create'));
});
test('filho não pode abrir nova delegação', async () => {
  const h = harness({ get: async () => ({ metadata: { sddWorker: true } }) }); await registerDispatch(h.ctx);
  await assert.rejects(h.tools.get('sdd_dispatch').execute(input, context()), /não podem delegar/);
});
test('locks excluem concorrência e podem ser readquiridos após conclusão', async () => {
  const key = randomUUID(); const release = await acquire(key, 'primeiro');
  await assert.rejects(acquire(key, 'segundo'), /ocupado/);
  await release(); await (await acquire(key, 'segundo'))();
});
test('limite global impede quarto worker e libera slots ao concluir', async () => {
  const releases = await Promise.all([0, 1, 2].map(i => acquire(`slot:${i}`, 'teste')));
  try {
    const h = harness(); await registerDispatch(h.ctx);
    await assert.rejects(h.tools.get('sdd_dispatch').execute(input, context()), /Três janelas/);
  } finally { await Promise.all(releases.map(r => r())); }
});
test('cancelamento interrompe a sessão filha', async () => {
  const controller = new AbortController();
  const h = harness({ prompt: async () => controller.abort(), wait: async () => {} }); await registerDispatch(h.ctx);
  await assert.rejects(h.tools.get('sdd_dispatch').execute(input, { ...context(), signal: controller.signal }), /Falha SDD/);
  assert.ok(h.calls.some(c => c[0] === 'interrupt'));
});
test('falha de worker preserva outcome e nunca declara conclusão da feature', async () => {
  const h = harness({ get: async ({ sessionID }) => ({ id: sessionID, location: { directory: process.cwd() }, model: { providerID: 'p', id: 'm' }, outcome: sessionID === 'child' ? 'failed' : undefined }) });
  await registerDispatch(h.ctx);
  const result = JSON.parse((await h.tools.get('sdd_dispatch').execute({ ...input, model: 'inherit' }, context())).content);
  assert.equal(result.outcome, 'failed'); assert.equal(result.requestedModel, 'inherit');
});
test('mesmo Git serializa diretórios distintos e libera a concessão', async t => {
  const { mkdtemp, mkdir, rm, realpath } = await import('node:fs/promises');
  const { tmpdir } = await import('node:os'); const { join } = await import('node:path');
  const { execFileSync } = await import('node:child_process');
  const root = await realpath(await mkdtemp(join(tmpdir(), 'sdd git ')));
  t.after(() => rm(root, { recursive: true, force: true }));
  execFileSync('git', ['init', '--quiet', root]); await mkdir(join(root, 'projeto'));
  let unblock; const waiting = new Promise(r => unblock = r);
  let started; const ready = new Promise(r => started = r);
  const h = harness({ wait: async () => { started(); await waiting; } }); await registerDispatch(h.ctx);
  const call = h.tools.get('sdd_dispatch').execute({ ...input, directory: root, gitRoot: root }, context());
  await ready;
  try { await assert.rejects(h.tools.get('sdd_dispatch').execute({ ...input, directory: join(root, 'projeto'), gitRoot: root }, context()), /ocupado/); }
  finally { unblock(); await call; }
  const next = harness(); await registerDispatch(next.ctx);
  await next.tools.get('sdd_dispatch').execute({ ...input, directory: root, gitRoot: root }, context());
});
test('retorno do worker envia apenas resposta final limitada, sem despejar histórico completo', async () => {
  const verboseLog = 'X'.repeat(15000);
  const h = harness({
    context: async () => [
      { type: 'user', content: [{ type: 'text', text: 'pacote gigante de entrada' }] },
      { type: 'assistant', content: [{ type: 'reasoning', text: 'raciocínio interno' }, { type: 'tool', name: 'bash', state: { status: 'completed', content: [{ type: 'text', text: verboseLog }] } }] },
      { type: 'assistant', content: [{ type: 'text', text: 'Unidade: U1 | Status: completed | Resumo compacto.' }] },
    ],
  });
  await registerDispatch(h.ctx);
  const result = JSON.parse((await h.tools.get('sdd_dispatch').execute(input, context())).content);
  assert.equal(result.messages, undefined);
  assert.equal(result.messageCount, 3);
  assert.equal(result.truncated, false);
  assert.equal(result.finalResponse, 'Unidade: U1 | Status: completed | Resumo compacto.');
  const truncated = summarizeContext([{ type: 'assistant', content: [{ type: 'text', text: verboseLog }] }], 100);
  assert.equal(truncated.truncated, true);
  assert.ok(truncated.finalResponse.includes('truncado pelo adaptador SDD'));
  assert.ok(truncated.finalResponse.length < 250);
});
test('worktrees distintos do mesmo repositório executam em paralelo e gitLockScope=repo serializa operações compartilhadas', async t => {
  const { mkdtemp, rm, realpath, writeFile } = await import('node:fs/promises');
  const { tmpdir } = await import('node:os'); const { join } = await import('node:path');
  const { execFileSync } = await import('node:child_process');
  const base = await realpath(await mkdtemp(join(tmpdir(), 'sdd wt ')));
  t.after(() => rm(base, { recursive: true, force: true }));
  const mainRepo = join(base, 'main');
  const wtA = join(base, 'wt-a');
  const wtB = join(base, 'wt-b');
  execFileSync('git', ['init', '--quiet', mainRepo]);
  await writeFile(join(mainRepo, 'README.md'), 'init\n');
  execFileSync('git', ['-C', mainRepo, '-c', 'user.email=test@example.com', '-c', 'user.name=Test', 'add', 'README.md']);
  execFileSync('git', ['-C', mainRepo, '-c', 'user.email=test@example.com', '-c', 'user.name=Test', 'commit', '--quiet', '-m', 'init']);
  execFileSync('git', ['-C', mainRepo, 'worktree', 'add', '--quiet', '-b', 'feat-a', wtA]);
  execFileSync('git', ['-C', mainRepo, 'worktree', 'add', '--quiet', '-b', 'feat-b', wtB]);
  let unblockA; const waitingA = new Promise(r => unblockA = r);
  let startedA; const readyA = new Promise(r => startedA = r);
  const hA = harness({ wait: async () => { startedA(); await waitingA; } }); await registerDispatch(hA.ctx);
  const callA = hA.tools.get('sdd_dispatch').execute({ ...input, directory: wtA, gitRoot: wtA }, context());
  await readyA;
  try {
    // Worktree B deve executar em paralelo com worktree A (escopo padrão: worktree)
    const hB = harness(); await registerDispatch(hB.ctx);
    const resB = JSON.parse((await hB.tools.get('sdd_dispatch').execute({ ...input, directory: wtB, gitRoot: wtB }, context())).content);
    assert.equal(resB.outcome, 'succeeded');
  } finally { unblockA(); await callA; }
  // Escopo repo serializa operações compartilhadas entre worktrees distintos do mesmo repositório
  let unblockRepo; const waitingRepo = new Promise(r => unblockRepo = r);
  let startedRepo; const readyRepo = new Promise(r => startedRepo = r);
  const hRepo1 = harness({ wait: async () => { startedRepo(); await waitingRepo; } }); await registerDispatch(hRepo1.ctx);
  const callRepo1 = hRepo1.tools.get('sdd_dispatch').execute({ ...input, directory: wtA, gitRoot: wtA, gitLockScope: 'repo' }, context());
  await readyRepo;
  try {
    const hRepo2 = harness(); await registerDispatch(hRepo2.ctx);
    await assert.rejects(hRepo2.tools.get('sdd_dispatch').execute({ ...input, directory: wtB, gitRoot: wtB, gitLockScope: 'repo' }, context()), /ocupado/);
  } finally { unblockRepo(); await callRepo1; }
});
