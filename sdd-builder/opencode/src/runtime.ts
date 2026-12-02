import type { Plugin } from '@opencode/plugin';
import { mkdir, realpath, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, relative, isAbsolute } from 'node:path';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { assets } from './resources.js';
type Context = Parameters<Plugin.Plugin['setup']>[0];
const locks = join(tmpdir(), 'opencode-sdd-builder-locks');
export async function acquire(name: string, owner: string) {
  await mkdir(locks, { recursive: true });
  const path = join(locks, createHash('sha256').update(name).digest('hex'));
  try { await mkdir(path); } catch (error) {
    if ((error as NodeJS.ErrnoException).code === 'EEXIST') throw new Error(`Recurso SDD ocupado: ${name}. Reconcilie a sessão antes de tentar novamente.`);
    throw error;
  }
  try { await writeFile(join(path, 'owner.json'), JSON.stringify({ owner, pid: process.pid, resource: name })); }
  catch (error) { await rm(path, { recursive: true }); throw error; }
  return () => rm(path, { recursive: true });
}
const MAX_RESPONSE_CHARS = 12_000;
function extractText(entry: unknown): string | undefined {
  if (typeof entry === 'string') return entry;
  if (!entry || typeof entry !== 'object') return undefined;
  const record = entry as Record<string, unknown>;
  if (Array.isArray(record.content)) {
    const texts = record.content
      .filter((part): part is { type: string; text: string } => Boolean(part && typeof part === 'object' && (part as Record<string, unknown>).type === 'text' && typeof (part as Record<string, unknown>).text === 'string'))
      .map(part => part.text);
    if (texts.length > 0) return texts.join('\n');
    return undefined;
  }
  if (typeof record.content === 'string') return record.content;
  if (typeof record.text === 'string') return record.text;
  return undefined;
}
export function summarizeContext(raw: unknown, maxChars = MAX_RESPONSE_CHARS): { finalResponse: string; messageCount: number; truncated: boolean } {
  const entries = Array.isArray(raw) ? raw : [];
  let selected: string | undefined;
  for (let i = entries.length - 1; i >= 0; i--) {
    const entry = entries[i];
    if (entry && typeof entry === 'object') {
      const role = (entry as Record<string, unknown>).type ?? (entry as Record<string, unknown>).role;
      if (role === 'assistant') {
        const text = extractText(entry);
        if (text !== undefined) { selected = text; break; }
      }
    }
  }
  if (selected === undefined && entries.length > 0) {
    const fallback = extractText(entries[entries.length - 1]);
    selected = fallback ?? JSON.stringify(entries[entries.length - 1]);
  }
  const text = selected ?? '';
  if (text.length > maxChars) {
    return {
      finalResponse: `${text.slice(0, maxChars)}\n...[truncado pelo adaptador SDD; consulte os artefatos em disco]`,
      messageCount: entries.length,
      truncated: true,
    };
  }
  return { finalResponse: text, messageCount: entries.length, truncated: false };
}
export async function registerDispatch(ctx: Context) {
  const agents: { name: string; worker: boolean }[] = JSON.parse(await readFile(join(assets, 'agents.json'), 'utf8'));
  await ctx.tool.transform(editor => {
    editor.add({ name: 'sdd_models', description: 'Consultar catálogo real e modelo padrão para overrides opcionais ou restrições SDD.', input: { type: 'object', properties: {}, additionalProperties: false }, execute: async () => ({ content: JSON.stringify({ models: await ctx.model.list(), default: await ctx.model.default() }) }) });
    editor.add({ name: 'sdd_dispatch', description: 'Executar pacote SDD em sessão isolada; no máximo 3 janelas globais, retorno limitado e lock por worktree ou repositório.', input: {
      type: 'object', properties: { agent: { type: 'string' }, directory: { type: 'string' }, model: { type: 'string', default: 'inherit', description: 'Override opcional providerID/modelID; omitido usa inherit.' }, gitRoot: { type: 'string' }, gitLockScope: { type: 'string', enum: ['worktree', 'repo'], default: 'worktree', description: 'Escopo do lock Git: worktree (padrão, permite worktrees distintos em paralelo) ou repo (serializa operações compartilhadas em --git-common-dir).' }, packet: { type: 'string' } }, required: ['agent', 'directory', 'packet'], additionalProperties: false,
    }, execute: async (raw, context) => {
      const input = raw as { agent: string; directory: string; model?: string; gitRoot?: string; gitLockScope?: 'worktree' | 'repo'; packet: string };
      const requestedModel = input.model === undefined ? 'inherit' : input.model;
      const gitLockScope = input.gitLockScope ?? 'worktree';
      if (gitLockScope !== 'worktree' && gitLockScope !== 'repo') throw new Error('gitLockScope inválido. Use worktree ou repo.');
      if (!agents.some(x => x.name === input.agent)) throw new Error('Agente SDD desconhecido.');
      const parent = await ctx.session.get({ sessionID: context.sessionID });
      if (parent.metadata?.sddWorker) throw new Error('Sessões filhas SDD não podem delegar. Retorne o plano ao root.');
      if (!isAbsolute(input.directory) || (input.gitRoot && !isAbsolute(input.gitRoot))) throw new Error('directory e gitRoot devem ser absolutos.');
      const directory = await realpath(input.directory);
      let model = parent.model;
      if (requestedModel !== 'inherit') {
        const models = (await ctx.model.list()).data;
        const selected = models.find(m => `${m.providerID}/${m.id}` === requestedModel);
        if (!selected) throw new Error('Modelo não disponível. Use somente fallback autorizado ou solicite alternativa; sem interação, retorne bloqueio.');
        model = { providerID: selected.providerID, id: selected.id };
      }
      if (!model) { const selected = (await ctx.model.default()).data; if (selected) model = { providerID: selected.providerID, id: selected.id }; }
      if (!model) throw new Error('Modelo herdado indisponível. Solicite alternativa; sem interação, retorne bloqueio.');
      await ctx.permission.assert({ sessionID: context.sessionID, agent: context.agent, action: 'sdd_dispatch', resources: [input.agent] });
      const boundary = relative(await realpath(parent.location.directory), directory);
      if (boundary.startsWith('..') || isAbsolute(boundary)) await ctx.permission.assert({ sessionID: context.sessionID, agent: context.agent, action: 'external_directory', resources: [`${directory}/*`] });
      let releaseSlot: undefined | (() => Promise<void>);
      for (let i = 0; i < 3; i++) {
        try { releaseSlot = await acquire(`slot:${i}`, context.sessionID); break; }
        catch (e) { if (!(e instanceof Error && e.message.startsWith('Recurso SDD ocupado'))) throw e; }
      }
      if (!releaseSlot) throw new Error('Três janelas SDD ocupadas. Aguarde as unidades ativas.');
      let releaseGit: undefined | (() => Promise<void>);
      let child: Awaited<ReturnType<Context['session']['create']>> | undefined;
      let safeToRelease = true;
      const interrupt = () => { if (child) void ctx.session.interrupt({ sessionID: child.id, resume: false }).catch(() => {}); };
      try {
        if (input.gitRoot) {
          const gitRoot = await realpath(input.gitRoot);
          const detected = await realpath(execFileSync('git', ['-C', directory, 'rev-parse', '--show-toplevel'], { encoding: 'utf8' }).trim());
          if (gitRoot !== detected) throw new Error('gitRoot não corresponde ao projeto alvo.');
          const releases: (() => Promise<void>)[] = [];
          releaseGit = async () => { for (const release of [...releases].reverse()) await release(); };
          if (gitLockScope === 'repo') {
            const common = execFileSync('git', ['-C', directory, 'rev-parse', '--path-format=absolute', '--git-common-dir'], { encoding: 'utf8' }).trim();
            releases.push(await acquire(`git-repo:${await realpath(common)}`, context.sessionID));
          }
          releases.push(await acquire(`git-worktree:${gitRoot}`, context.sessionID));
        }
        context.signal.throwIfAborted();
        child = await ctx.session.create({ parentID: context.sessionID, title: `SDD ${input.agent}`, agent: input.agent, model, location: { directory }, metadata: { sddWorker: true, requestedModel }, permissions: [
          { action: 'subagent', resource: '*', effect: 'deny' },
          { action: 'sdd_dispatch', resource: '*', effect: 'deny' },
          ...(!input.gitRoot ? [{ action: 'edit', resource: '*', effect: 'deny' as const }, { action: 'shell', resource: '*', effect: 'deny' as const }] : []),
        ] });
        context.signal.addEventListener('abort', interrupt, { once: true });
        context.signal.throwIfAborted();
        await ctx.session.prompt({ sessionID: child.id, text: input.packet });
        safeToRelease = false;
        await ctx.session.wait({ sessionID: child.id });
        safeToRelease = true;
        context.signal.throwIfAborted();
        const result = await ctx.session.get({ sessionID: child.id });
        const summary = summarizeContext(await ctx.session.context({ sessionID: child.id }));
        return { content: JSON.stringify({ sessionID: child.id, outcome: result.outcome, requestedModel, resolvedModel: model, effectiveModel: result.model, ...summary }) };
      } catch (error) {
        if (child) {
          try { await ctx.session.interrupt({ sessionID: child.id, resume: false }); await ctx.session.wait({ sessionID: child.id }); safeToRelease = true; }
          catch { safeToRelease = false; }
        }
        throw new Error(`Falha SDD${child ? ` na sessão ${child.id}` : ''}: ${String(error)}${safeToRelease ? '' : '. Locks preservados; reconciliação manual obrigatória.'}`);
      } finally {
        context.signal.removeEventListener('abort', interrupt);
        if (safeToRelease) { await releaseGit?.(); await releaseSlot(); }
      }
    } });
  });
}
