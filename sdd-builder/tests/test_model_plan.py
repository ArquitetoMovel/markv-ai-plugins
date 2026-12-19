"""Contratos determinísticos de planejamento de modelos e esforço por harness (F11)."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FEATURE = ROOT / "skills/feature-builder/SKILL.md"
SPEC = ROOT / "skills/spec-builder/SKILL.md"
ORCHESTRATOR = ROOT / "skills/orchestrator-builder/SKILL.md"
UNIT = ROOT / "skills/work-unit/SKILL.md"
MODEL = FEATURE.parent / "references/model-selection.md"
PARALLEL = FEATURE.parent / "references/parallel-execution.md"
WAVE = FEATURE.parent / "references/wave-execution.md"
DAG = ORCHESTRATOR.parent / "references/dag-scheduler.md"
README = ROOT / "README.md"
COORDINATORS = (MODEL, PARALLEL, FEATURE, SPEC, ORCHESTRATOR)
TREES = (("agents", ".md"), ("copilot-agents", ".agent.md"), ("antigravity-agents", ".md"))
ROLES = ("spec", "implementation", "integration", "test-authoring", "test-execution", "diagnostic")
FIELDS = ("origin", "requested", "resolved", "effective")
REASONING = tuple("reasoning_" + field for field in FIELDS)
MODELS = tuple("model_" + field for field in FIELDS)
SOURCES = ("session", "cli-local-config", "informative-reference")
UNKNOWN = "não informado pelo host"
UNSUPPORTED = "não suportado pelo host"
MATRIX = {
    "Antigravity Agy CLI": ("Gemini 4 Neon", "Hydrogen", "Helium", "Opus 5.5", "Low", "Medium", "High", "XHigh"),
    "Codex": ("GPT Astra 6.3", "GPT Sol 6.2", "reasoning", "effort"),
    "Claude Code": ("Opus 5.5", "Sonnet 5.5", "effort"),
    "OpenCode": ("providerID/modelID", "sdd_models", "reasoning"),
    "Pi": ("sessão", "reasoning"),
    "Agent do Grok Build": ("Cursor", "reasoning"),
}


def agents(*names):
    return [ROOT / folder / (name + suffix) for name in names for folder, suffix in TREES]


def read(path):
    return path.read_text(encoding="utf-8")


def plain(text):
    """Preserva identificadores, removendo ênfases e quebras de linha."""
    return " ".join(text.replace("`", "").replace("**", "").split())


def section(path, title):
    """Recorta a seção e suas subseções sem confundir títulos dentro de exemplos."""
    lines = read(path).splitlines()
    start = fence = None
    for index, line in enumerate(lines):
        if line.lstrip().startswith(("```", "~~~")):
            fence = None if fence else line.lstrip()[:3]
        heading = re.match(r"^(#+)\s+(.+)", line)
        if fence or not heading:
            continue
        if start is None:
            if re.match(title, plain(heading[2]), re.I):
                start, level = index, len(heading[1])
        elif len(heading[1]) <= level:
            return "\n".join(lines[start:index])
    if start is None:
        raise AssertionError(f"Seção {title!r} ausente em {path.name}")
    return "\n".join(lines[start:])


def json_blocks(text):
    """Lê cada exemplo, rejeitando também os números não finitos aceitos por padrão."""
    def invalid(value):
        raise ValueError(f"Constante JSON inválida: {value}")

    blocks = re.findall(r"(?ims)^[ \t]*(`{3,}|~{3,})[ \t]*json[ \t]*\n(.*?)^[ \t]*\1[ \t]*$", text)
    if not blocks:
        raise AssertionError("Nenhum exemplo JSON encontrado")
    return [json.loads(body, parse_constant=invalid) for _, body in blocks]


class TestModelPlanContracts(unittest.TestCase):
    """Valida o contrato publicado, sem simular sessões de LLM."""

    def contains(self, text, *terms):
        for term in terms:
            if not re.search(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", text):
                self.fail(f"Termo ausente ou incompleto: {term!r}")

    def matches(self, text, *patterns):
        for pattern in patterns:
            if not re.search(pattern, text, re.I):
                self.fail(f"Regra ausente: {pattern}")

    def packaging(self, *args):
        result = subprocess.run(
            [sys.executable, "-B", "scripts/antigravity_packaging.py", *args, "--json"],
            cwd=ROOT, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["status"], "ok", report)
        return report

    def test_default_behavior_preserved_without_model_plan(self):
        """TC01 — A ausência da flag e de escolhas preserva a herança."""
        paths = agents("sdd-builder", "sdd-spec-builder", "sdd-feature-builder")
        for path in (*COORDINATORS, *paths):
            with self.subTest(path=path.relative_to(ROOT)):
                text = plain(read(path))
                self.contains(text, "--model-plan", "opt-in", "implementation-model=inherit", "test-model=inherit")
                self.matches(text, r"sem (?:a flag|--model-plan)", r"sem [^.]{0,60}perguntas[^.]{0,40}bloqueio")

    def test_dynamic_catalog_discovery_order_and_six_harnesses_reference(self):
        """TC02 — As três fontes seguem a ordem de consulta e a matriz é informativa."""
        discovery = section(MODEL, r"6\.2\b")
        levels = re.split(r"(?m)^\s*\d+[.)]\s+", discovery)
        self.assertEqual(len(levels), 4)
        self.contains(levels[1], "session", "sessão")
        self.matches(levels[1], "schema|enum")
        self.contains(levels[2], "cli-local-config", "CLI", "local", "sdd_models")
        self.matches(plain(levels[2]), r"(?:nunca|sem|proib\w*)[^.]{0,100}credenciais")
        self.contains(levels[3], "informative-reference", "informativa")
        self.matches(plain(levels[3]), r"acesso da conta não verificado|sem presumir acesso")
        rows = [plain(line) for line in discovery.splitlines() if line.strip().startswith("|")]
        self.assertEqual(len(rows[2:]), 6)
        for harness, terms in MATRIX.items():
            with self.subTest(harness=harness):
                matches = [row for row in rows if row.split("|")[1].strip().startswith(harness)]
                self.assertEqual(len(matches), 1)
                self.contains(matches[0], *terms)

    def test_interactive_role_group_selection_and_inherit_preservation(self):
        """TC03 — A escolha por papel ou grupo antecede alterações no projeto."""
        for path, title in ((MODEL, r"6\.3\b"), (FEATURE, "Step 5"), (SPEC, "Planejamento de modelos"),
                            (ORCHESTRATOR, r"1\.3\b")):
            with self.subTest(path=path.relative_to(ROOT)):
                flow = plain(section(path, title))
                self.contains(flow, "--model-plan", "fonte", "modelos", "reasoning", "inherit",
                              "programação", "testes", "todos")
                self.matches(flow, r"antes [^.]{0,65}\bspec\b[^.]{0,60}arquivos[^.]{0,65}in-progress",
                             r"exib\w*[^.]{0,110}fonte")
                roles = section(path, "Opções Suportadas") if path == ORCHESTRATOR else flow
                self.contains(roles, *ROLES)

    def test_strict_harness_validation_and_zero_prompt_simulation(self):
        """TC04 — Incompatibilidade bloqueia o despacho sem troca silenciosa."""
        for path in (*COORDINATORS, UNIT):
            with self.subTest(path=path.relative_to(ROOT)):
                text = plain(read(path))
                self.contains(text, "MP002", "MP003")
                self.matches(text, r"mecanismo (?:real|nativo)",
                             r"(?:proib\w*|nunca|não)[^.]{0,60}simul\w*[^.]{0,110}prompt",
                             r"MP00[23][^.]+(?:bloque\w*|blocked).{0,120}papel.{0,60}solicitado"
                             r"[^.]*motivo.{0,70}alternativas reais",
                             r"(?:sem|nunca|never|nem|proib\w*)[^.]{0,155}substitu\w*[^.]{0,70}(?:silêncio|silenciosa\w*)[^.]{0,30}inherit"
                             r"|nunca substitu\w*[^.]{0,80}inherit em silêncio")

    def test_unsupported_reasoning_host_and_informative_only_fallback(self):
        """TC05 — A confirmação não transforma referência em acesso verificado."""
        for path, text in ((MODEL, section(MODEL, r"6\.4\b")), (UNIT, read(UNIT))):
            with self.subTest(path=path.name):
                text = plain(text)
                self.contains(text, "MP004", "MP005", UNSUPPORTED, "reasoning_effective")
                self.matches(text, r"não suportado pelo host.{0,175}confirmação explícita.{0,115}inherit",
                             r"informativ\w*.{0,100}acesso da conta.{0,100}(?:bloque\w*|blocked)",
                             r"override (?:explícito )?não verificável")
        self.matches(plain(section(MODEL, r"6\.4\b")), r"MP005.{0,380}confirmação explícita ou ajuste")

    def test_noninteractive_ci_batch_blocks_immediately_with_explicit_overrides(self):
        """TC06 — MP001 termina sem aguardar, escrever ou marcar progresso."""
        for path in (*COORDINATORS, *agents("sdd-builder")):
            with self.subTest(path=path.relative_to(ROOT)):
                text = plain(read(path))
                self.matches(text, r"(?:CI|batch).{0,155}MP001|MP001.{0,155}(?:CI|batch)",
                             r"(?:imediat\w*.{0,60}MP001|MP001.{0,140}imediat\w*)",
                             r"MP001.{0,170}sem [^.]{0,45}(?:esper|aguard)[^.]{0,95}arquivos"
                             r"[^.]{0,85}(?:roadmap|in-progress|prd_map_progress)")
                self.contains(text, "opções", "implementation-model", "test-model", "spec-model", "reasoning")
                self.matches(text, r"(?:spec|test|implementation|\*)-reasoning")
        payload, = json_blocks(section(MODEL, r"6\.5\b"))
        self.assertEqual((payload["status"], payload["code"]), ("blocked", "MP001"))
        self.assertIn(payload["discovery_source"], SOURCES)
        for key in ("models", "reasoning_levels"):
            self.assertTrue(payload["discovered_options"][key])
        examples = " ".join(payload["explicit_override_examples"])
        for role in (*ROLES, "test"):
            self.contains(examples, role + "-model", role + "-reasoning")
        self.contains(examples, "reasoning")

    def test_self_contained_packet_propagates_model_and_reasoning(self):
        """TC07 — O pacote leva os valores resolvidos e o retorno acrescenta os efetivos."""
        self.contains(section(UNIT, "Entrada obrigatória"), *MODELS[:3], *REASONING[:3])
        self.contains(section(UNIT, "Retorno obrigatório"), *REASONING, UNKNOWN, UNSUPPORTED)
        packets = {
            SPEC: read(SPEC).split("B.5:", 1)[1].split("B.6:", 1)[0],
            ORCHESTRATOR: section(ORCHESTRATOR, r"2\.1\b"),
            PARALLEL: section(PARALLEL, "Decomposição"),
            **{path: read(path) for path in agents("sdd-test-specialist")},
        }
        for path, packet in packets.items():
            with self.subTest(path=path.relative_to(ROOT)):
                self.contains(packet, *MODELS, *REASONING)
                if path in (SPEC, ORCHESTRATOR):
                    self.contains(packet, "spec-worker")
                self.matches(plain(packet), r"(?:proib\w*|nunca|não)[^.]{0,60}(?:tro[cq]|alter)\w*"
                             r"[^.]{0,65}modelo[^.]{0,65}reasoning",
                             r"(?:proib\w*|nunca|não)[^.]{0,65}simul\w*")

    def test_layer1_ledger_checkpoint_plan_and_report_reasoning_audit_fields(self):
        """TC08 — A trilha completa é legível nos planos, tentativas e relatórios."""
        for path in (WAVE, DAG):
            effective = set()
            for index, ledger in enumerate(json_blocks(read(path))):
                with self.subTest(path=path.name, example=index):
                    self.assertTrue(ledger["units"])
                    for unit in ledger["units"]:
                        for key in (*MODELS, *REASONING):
                            self.assertIsInstance(unit[key], str)
                            self.assertTrue(unit[key].strip(), key)
                        for prefix in ("model", "reasoning"):
                            self.assertIn(unit[prefix + "_origin"], ("explicit", "preference", "default"))
                        effective.add(unit["reasoning_effective"])
            self.assertTrue({UNKNOWN, UNSUPPORTED} <= effective, effective)
        for path, title in ((MODEL, r"3\."), (ORCHESTRATOR, r"1\.4\b"), (FEATURE, "Step 5"),
                            (WAVE, r"2\.2\b"), (DAG, r"6\.2\b"), (FEATURE, "Step 10"),
                            (ORCHESTRATOR, "Passo 4")):
            with self.subTest(path=path.relative_to(ROOT), title=title):
                self.contains(section(path, title), *MODELS, *REASONING)

    def test_override_syntax_precedence_and_group_granularity_rules(self):
        """TC09 — Cada campo é resolvido por escopo sem reconfigurar o orquestrador."""
        for path in (MODEL, PARALLEL, FEATURE, ORCHESTRATOR):
            with self.subTest(path=path.relative_to(ROOT)):
                text = plain(read(path))
                table = "\n".join(line for line in read(path).splitlines() if line.lstrip().startswith("|"))
                for role in (*ROLES, "test"):
                    self.contains(table, role + "-model", role + "-reasoning")
                self.contains(table, "all-models", "reasoning")
                self.matches(text, r"papel individual.{1,330}?grupo específico.{1,155}?(?:global|todos)"
                             r".{1,130}?interativ\w*.{1,110}?preferência (?:já )?aceita.{1,95}?inherit",
                             r"papéis (?:sem escolha|não alterados)[^.]{0,65}inherit",
                             r"nenhum\w*[^.]{0,90}altera[^.]{0,30}modelo[^.]{0,70}esforço[^.]{0,60}orquestrador principal")

    def test_cross_feature_coherence_agents_skills_and_readme(self):
        """TC10 — Os cinco pacotes mantêm os mesmos agentes e as sete skills."""
        names = {path.stem for path in (ROOT / "agents").glob("*.md")}
        self.assertEqual(len(names), 13)
        for tree, suffix in TREES:
            self.assertEqual({path.name for path in (ROOT / tree).glob("*.md")}, {name + suffix for name in names})
        for name in names:
            with self.subTest(agent=name):
                bodies = []
                for path in agents(name):
                    header, body = re.split(rb"(?m)^---[ \t]*\r?\n", path.read_bytes(), maxsplit=2)[1:]
                    if path.parent.name == "antigravity-agents":
                        self.assertNotRegex(header, rb"(?m)^\s*tools\s*:")
                    bodies.append(body)
                self.assertEqual(bodies[0], bodies[1])
                self.assertEqual(bodies[0], bodies[2])
        self.assertEqual(len(list((ROOT / "skills").glob("*/SKILL.md"))), 7)
        self.assertEqual({p.name for p in ROOT.glob(".*-plugin") if p.is_dir()},
                         {".claude-plugin", ".cursor-plugin", ".antigravity-plugin"})
        for manifest in (".plugin/plugin.json", "plugin.json", "opencode/package.json"):
            self.assertTrue((ROOT / manifest).is_file())
        for host in ("codex", "pi"):
            for directory in (host, host + "-agents", "." + host + "-plugin"):
                self.assertFalse((ROOT / directory).exists(), directory)
        for path in [*ROOT.glob("skills/**/*.md"), *agents(*names), README]:
            self.assertNotRegex(read(path), r"\b(?:test-specialist|diagnostic)-worker\b", path)
        guide = section(README, r".*--model-plan")
        self.contains(plain(guide), "--model-plan", *MATRIX, *ROLES, *REASONING, "MP001", "CI", "batch")
        self.contains(read(README), "test_model_plan.py")

    def test_ledger_legacy_defaults_and_role_policy_consistency(self):
        """TC11 — Preserva capacidades e desvios e liga cada tentativa à política do papel."""
        required = {"harnessToolProfile", "readOnlyShellCapability", "workerSlotCap", "cleanContextParam",
                    "contextTelemetry", "sessionRollover", "subagentToolRegistry", "dynamicSubagentFallback"}
        for path in (WAVE, DAG):
            entries = [plain(entry) for entry in re.split(r"(?m)^(?=[-|])", read(path))]
            for key, default in zip(REASONING, ("default", "inherit", "inherit", UNKNOWN)):
                self.assertTrue(any(re.search(rf"{key}.*ausente.{{0,65}}{default}", entry)
                                    for entry in entries), (path.name, key))
            for index, ledger in enumerate(json_blocks(read(path))):
                with self.subTest(path=path.name, example=index):
                    self.assertTrue(required <= ledger["capabilities"].keys())
                    self.assertTrue(ledger["orchestration_deviations"])
                    for deviation in ledger["orchestration_deviations"]:
                        self.assertIn(deviation["actionability"], ("user-action", "harness-limitation"))
                        self.assertTrue(deviation["requeue_opportunity"])
                    plan = ledger["model_plan"]
                    self.assertIsInstance(plan["enabled"], bool)
                    self.assertEqual(plan["harness"], ledger["capabilities"]["harness"])
                    self.assertIn(plan["discovery_source"], SOURCES if plan["enabled"] else (*SOURCES, None))
                    self.assertEqual(set(plan["roles"]), set(ROLES))
                    for unit in ledger["units"]:
                        role = "spec" if unit["role"] == "spec-worker" else unit["role"]
                        for key in (*MODELS[:3], *REASONING[:3]):
                            self.assertEqual(unit[key], plan["roles"][role][key], (unit["unit_id"], key))
                        if unit["reasoning_resolved"] == UNSUPPORTED:
                            self.assertEqual(unit["reasoning_effective"], UNSUPPORTED)

    def test_exported_bundle_preserves_model_plan_contracts(self):
        """TC12 — O bundle real exporta as mesmas fontes do planejamento."""
        with tempfile.TemporaryDirectory() as tmp:
            bundle = Path(tmp) / "sdd-builder-plugin"
            report = self.packaging("--export-bundle", str(bundle))
            self.assertEqual((report["agent_count"], report["skill_count"]), (13, 7))
            for source in (*COORDINATORS, UNIT, WAVE, DAG, README):
                target = bundle / source.relative_to(ROOT)
                self.assertEqual(target.read_bytes(), source.read_bytes(), target)
            for source in (ROOT / "antigravity-agents").glob("*.md"):
                self.assertEqual((bundle / "agents" / source.name).read_bytes(), source.read_bytes(), source.name)

    def test_opencode_catalog_and_dispatch_contract(self):
        """TC13 — O catálogo informa modelos e o despacho só aceita parâmetros reais."""
        runtime = plain(read(ROOT / "opencode/src/runtime.ts"))
        catalog, dispatch = runtime.split("sdd_models", 1)[1].split("sdd_dispatch", 1)
        self.contains(catalog, "ctx.model.list()", "ctx.model.default()")
        schema = dispatch.split("execute:", 1)[0]
        self.matches(schema, r"model\s*:\s*\{[^}]*default\s*:\s*['\"]inherit['\"]",
                     r"additionalProperties\s*:\s*false")
        self.assertNotRegex(schema, r"\b(?:reasoning|effort|variant)\s*:")
        self.contains(section(MODEL, "OpenCode"), "sdd_models", "providerID/modelID", "sdd_dispatch",
                      "inherit", "MP004", "reasoning_effective", UNSUPPORTED)
        self.matches(plain(read(README)), r"sdd_dispatch[^.]{0,110}não expõe reasoning.{0,80}MP004")

    def test_full_multihost_validation_and_model_plan_contract_e2e(self):
        """TC14 — Executa a auditoria multi-host e percorre os contratos publicados."""
        checked = self.packaging("--check")["checked"]
        self.assertEqual(checked["agent_count"], 13)
        self.assertEqual(checked["forbidden_antigravity_tools_found"], 0)
        self.assertEqual((checked["plugin_manifests"], checked["marketplace_manifests"]), (5, 4))
        self.assertIs(checked["opencode_package"], True)
        self.assertEqual(len(list(ROOT.glob("skills/*/SKILL.md"))), 7)
        router = plain(read(ROOT / "agents/sdd-builder.md"))
        self.matches(router, r"encaminh\w*[^.]{0,60}--model-plan[^.]{0,70}overrides",
                     r"nunca[^.]{0,80}simul\w*[^.]{0,70}prompt")
        self.contains(router, "model-selection.md", "MP001", "spec-worker", "work-unit")
        self.contains(section(MODEL, r"6\."), *SOURCES, *ROLES, *REASONING)
        for path in (SPEC, UNIT, PARALLEL, WAVE, DAG, FEATURE, ORCHESTRATOR, README):
            with self.subTest(path=path.relative_to(ROOT)):
                self.contains(read(path), *MODELS, *REASONING, UNKNOWN, UNSUPPORTED)
                if path in COORDINATORS or path == README:
                    self.contains(read(path), "--model-plan", "MP001", "model-selection.md")


if __name__ == "__main__":
    unittest.main()
