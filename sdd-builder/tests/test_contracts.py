"""Suíte de testes determinística para contratos SDD de capacidades, fallback e Apple/Xcode.

Cobre os casos de teste das Fases 2, 3 e 4 da feature F08 (TC06–TC12, TC16–TC17)
utilizando exclusivamente Python 3.9+ stdlib e unittest.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"

MODEL_SELECTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "model-selection.md"
WAVE_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "wave-execution.md"
PARALLEL_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "parallel-execution.md"
FEATURE_BUILDER_SKILL_PATH = SKILLS_DIR / "feature-builder" / "SKILL.md"
SPEC_BUILDER_SKILL_PATH = SKILLS_DIR / "spec-builder" / "SKILL.md"
WORK_UNIT_SKILL_PATH = SKILLS_DIR / "work-unit" / "SKILL.md"
README_PATH = PLUGIN_ROOT / "README.md"

AGENT_TREES: Tuple[Tuple[str, str], ...] = (
    ("agents", ".md"),
    ("copilot-agents", ".agent.md"),
    ("antigravity-agents", ".md"),
)

F08_EVOLVED_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-builder",
    "sdd-solution-builder",
    "sdd-spec-builder",
    "sdd-feature-builder",
    "sdd-swift-specialist",
    "sdd-test-specialist",
)
COORDINATOR_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-builder",
    "sdd-solution-builder",
    "sdd-spec-builder",
    "sdd-feature-builder",
)
CANONICAL_DERIVED_DATA_PATH = "<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData"
CANONICAL_WAVE_DERIVED_DATA_PATH = (
    "<git-common-dir>/sdd-runs/<run-id>/artifacts/DerivedData-<feature-id>"
)
FRONTMATTER_BYTES_RE = re.compile(
    rb"\A---[ \t]*\r?\n(?:.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)",
    re.DOTALL,
)

SUBAGENT_TOOL_REGISTRY_VALUES: Tuple[str, ...] = (
    "nativo-compatível",
    "incompatível-claude-tools",
    "silent-tool-starvation",
    "não-aplicável",
)
DYNAMIC_SUBAGENT_FALLBACK_VALUES: Tuple[str, ...] = (
    "disponível (define_subagent)",
    "indisponível",
)

FALLBACK_CONTRACT_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-builder",
    "sdd-spec-builder",
    "sdd-feature-builder",
)
FORBID_INLINE_AGENT_SLUGS: Tuple[str, ...] = ("sdd-builder",)
MODE_DISTINCTION_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-builder",
    "sdd-solution-builder",
)
APPLE_XCODE_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-swift-specialist",
    "sdd-test-specialist",
)

LITERAL_TOOL_REGISTRY_ERROR_RE = re.compile(
    r"unknown component:\s*tool\b.{0,40}\bnot found in registry\b",
    re.IGNORECASE,
)
MODEL_INHERIT_RE = re.compile(
    r"\bmodel:\s*inherit\b|heran[çc]a\s+de\s+modelos?",
    re.IGNORECASE,
)
CLEAN_CONTEXT_RE = re.compile(
    r"\b(?:janela\s+limpa|contexto\s+limpo)\b",
    re.IGNORECASE,
)
CONCURRENCY_CAP_RE = re.compile(
    r"min\(\s*max-workers\s*,\s*(?:workerSlotCap|available_host_slots)\s*\)"
)
ENABLE_WRITE_TOOLS_TRUE_RE = re.compile(
    r"EnableWriteTools.{0,220}\btrue\b",
    re.IGNORECASE,
)
ENABLE_WRITE_TOOLS_FALSE_RE = re.compile(
    r"EnableWriteTools.{0,500}\bfalse\b",
    re.IGNORECASE,
)
DEVIATION_LINK_RE = re.compile(
    r"(?:tool-registry-fallback.{0,160}Desvios\s+de\s+Orquestra[çc][aã]o"
    r"|Desvios\s+de\s+Orquestra[çc][aã]o.{0,160}tool-registry-fallback)",
    re.IGNORECASE,
)
FORBID_INLINE_WHEN_DEFINE_SUBAGENT_AVAILABLE_RE = re.compile(
    r"(?:"
    r"(?:n[aã]o|proibido|nunca)[^.]{0,160}(?:degrad\w*|ca[ií]\w*|execut\w*)[^.]{0,60}\binline\b"
    r"[^.]{0,180}define_subagent[^.]{0,80}dispon[ií]vel"
    r"|"
    r"define_subagent[^.]{0,100}dispon[ií]vel[^.]{0,140}(?:proibido|n[aã]o|nunca)"
    r"[^.]{0,120}(?:degrad\w*|ca[ií]\w*|execut\w*)[^.]{0,60}\binline\b"
    r")",
    re.IGNORECASE,
)
REQUIRE_DEVIATION_REGISTRATION_RE = re.compile(
    r"registr\w*[^.]{0,80}tool-registry-fallback[^.]{0,80}Desvios\s+de\s+Orquestra[çc][aã]o",
    re.IGNORECASE,
)
UNAVAILABLE_FALLBACK_RE = re.compile(
    r"(?:define_subagent|dynamicSubagentFallback)[^.]{0,120}indispon[ií]vel",
    re.IGNORECASE,
)
SINGLE_PROJECT_CONTROLLED_DEGRADATION_RE = re.compile(
    r"(?:"
    r"single-project[^.]{0,180}degrada[çc][aã]o[^.]{0,40}controlada"
    r"|"
    r"degrada[çc][aã]o[^.]{0,40}controlada[^.]{0,60}single-project"
    r")",
    re.IGNORECASE,
)
SINGLE_PROJECT_DEVIATION_RE = re.compile(
    r"(?:"
    r"single-project[^.]{0,200}Desvios\s+de\s+Orquestra[çc][aã]o"
    r"|"
    r"Desvios\s+de\s+Orquestra[çc][aã]o[^.]{0,120}degrada[çc][aã]o[^.]{0,40}controlada"
    r")",
    re.IGNORECASE,
)
SOLUTION_MODE_INLINE_FORBIDDEN_RE = re.compile(
    r"(?:sem\s+executar\s+inline|nunca\s+execut\w*\s+inline|n[aã]o\s+execut\w*\s+inline)"
    r"[^.]{0,40}chat\s+da\s+solu[çc][aã]o",
    re.IGNORECASE,
)

# Contratos Apple/Xcode e pré-checagem macOS (Fase 3: TC10–TC12)
DERIVED_DATA_SHARED_CONTRACT_RE = re.compile(
    r"(?:-derivedDataPath|derived_data_path)(?:(?!\.\s).){0,120}expl[íi]cito\s+e\s+id[êe]ntico"
    r"(?:(?!\.\s).){0,120}(?:xcodebuild\s+)?build\s*/\s*(?:xcodebuild\s+)?build-for-testing"
    r"(?:(?!\.\s).){0,80}(?:xcodebuild\s+)?test-without-building",
    re.IGNORECASE,
)
DERIVED_DATA_FORBID_REUSE_RE = re.compile(
    r"(?:proibido|n[aã]o|nunca)(?:(?!\.\s).){0,40}reaproveitar\s+silenciosamente"
    r"(?:(?!\.\s).){0,40}DerivedData\s+distinto"
    r"(?:(?!\.\s).){0,120}(?:executar|rodar)\s+(?:xcodebuild\s+)?test-without-building"
    r"(?:(?!\.\s).){0,40}sem\s+confirm\w*"
    r"(?:(?!\.\s).){0,180}(?:derived_data_path|-derivedDataPath)",
    re.IGNORECASE,
)
DERIVED_DATA_ABORT_ON_DIVERGENCE_RE = re.compile(
    r"(?:divergent\w*|diverg[êe]ncia)(?:(?!\.\s).){0,150}abort\w*\s+(?:xcodebuild\s+)?test-without-building"
    r"(?:(?!\.\s).){0,80}execut\w*\s+(?:xcodebuild\s+)?build-for-testing"
    r"(?:(?!\.\s).){0,100}xcodebuild\s+test\s+completo"
    r"(?:(?!\.\s).){0,60}-derivedDataPath\s+can[ôo]nico",
    re.IGNORECASE,
)
MACOS_SESSION_PREFLIGHT_RE = re.compile(
    r"pr[ée]-checagem(?:(?!\.\s).){0,80}(?:sess[aã]o\s+gr[áa]fica|macOS)",
    re.IGNORECASE,
)
MACOS_UNLOCKED_SESSION_RE = re.compile(
    r"sess[aã]o\s+gr[áa]fica\s+macOS\s+desbloqueada",
    re.IGNORECASE,
)
LOCAL_AUTH_ERROR_RE = re.compile(
    r"(?:com\.apple\.)?LocalAuthentication\s+Code=-4"
    r"(?:(?!\.\s).){0,40}System\s+authentication\s+is\s+running",
    re.IGNORECASE,
)
ELEMENT_WINDOW_SHIELD_RE = re.compile(
    r"elementWindow\s*<\s*shield",
    re.IGNORECASE,
)
XCUITEST_SOFT_FAIL_RE = re.compile(
    r"classifiqu\w*(?:(?!\.\s).){0,30}apenas\s+XCUITest(?:(?!\.\s).){0,40}Soft-fail\s+ambiental",
    re.IGNORECASE,
)
STEP_4_2_SOFT_FAIL_TRACKING_RE = re.compile(
    r"Soft-fail\s+ambiental\s+conhecido(?:(?!\.\s).){0,40}Plano\s+Inicial"
    r"(?:(?!\.\s).){0,30}ledger\.json",
    re.IGNORECASE,
)
UNIT_INTEGRATION_CONTINUITY_RE = re.compile(
    r"(?:preserv\w*|mant\w*)(?:(?!\.\s).){0,25}"
    r"(?:integralmente\s+a\s+execu[çc][aã]o|a\s+execu[çc][aã]o\s+integral)"
    r"(?:(?!\.\s).){0,40}unit[áa]ri\w*\s+e\s+de\s+integra[çc][aã]o"
    r"(?:(?!\.\s).){0,30}Swift\s+Testing\s*/\s*XCTest",
    re.IGNORECASE,
)
FORBID_MASKING_E2E_AS_PASSED_RE = re.compile(
    r"(?:nunca|n[aã]o|proibido)(?:(?!\.\s).){0,30}mar(?:que|car)\s+casos\s+E2E"
    r"(?:\s*\(XCUITest\))?\s+n[aã]o\s+executados"
    r"(?:(?!\.\s).){0,60}como\s+passed"
    r"(?:(?!\.\s).){0,40}(?:nem|ou)\s+crit[ée]rios\s+de\s+aceite\s+dependentes\s+de\s+E2E\s+como\s+✓",
    re.IGNORECASE,
)
REPRODUCIBLE_XCODEBUILD_COMMAND_RE = re.compile(
    r"(?:registr\w*|emit\w*|inclu\w*)(?:(?!\.\s).){0,60}comando\s+xcodebuild"
    r"(?:(?!\.\s).){0,40}reproduz[íi]vel"
    r"(?:(?!\.\s).){0,40}-derivedDataPath(?:(?!\.\s).){0,20}-resultBundlePath"
    r"(?:(?!\.\s).){0,40}para\s+execu[çc][aã]o(?:\s+posterior)?\s+em\s+sess[aã]o\s+gr[áa]fica\s+desbloqueada",
    re.IGNORECASE,
)


def _rel(path: Path) -> str:
    """Retorna o caminho relativo à raiz do plugin para mensagens concisas."""
    return path.relative_to(PLUGIN_ROOT).as_posix()


def _read_text(path: Path) -> str:
    """Lê arquivo Markdown em UTF-8 garantindo sua existência."""
    if not path.is_file():
        raise AssertionError(f"Arquivo esperado não encontrado: {_rel(path)}")
    return path.read_text(encoding="utf-8")


def _extract_markdown_body_bytes(path: Path) -> bytes:
    """Retorna os bytes exatos do corpo Markdown após o segundo delimitador `---`."""
    if not path.is_file():
        raise AssertionError(f"Arquivo esperado não encontrado: {_rel(path)}")
    raw = path.read_bytes()
    match = FRONTMATTER_BYTES_RE.match(raw)
    if match is None:
        raise AssertionError(
            f"Frontmatter YAML delimitado por '---' ausente ou malformado em {_rel(path)}."
        )
    body = raw[match.end():]
    if not body.strip():
        raise AssertionError(f"Corpo Markdown vazio após o segundo '---' em {_rel(path)}.")
    return body


def _plain_normalized(text: str) -> str:
    """Remove ênfase Markdown simples e normaliza espaços/quebras de linha."""
    stripped = text.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", stripped).strip()


def _agent_paths_for_slugs(slugs: Sequence[str]) -> List[Path]:
    """Expande os slugs de agentes para as 3 árvores (Claude/Cursor, Copilot, Antigravity)."""
    paths: List[Path] = []
    for slug in slugs:
        for tree_dir, suffix in AGENT_TREES:
            paths.append(PLUGIN_ROOT / tree_dir / f"{slug}{suffix}")
    return paths


def _extract_markdown_section(content: str, heading_pattern: str, level: int) -> str:
    """Extrai o conteúdo de uma seção Markdown respeitando blocos cercados."""
    lines = content.splitlines()
    start_re = re.compile(rf"^#{{{level}}}\s+{heading_pattern}", re.IGNORECASE)
    stop_re = re.compile(rf"^#{{1,{level}}}\s+")
    fence_re = re.compile(r"^\s*(`{3,}|~{3,})")

    in_fence = False
    fence_char = ""
    fence_len = 0
    start_idx: Optional[int] = None

    for idx, line in enumerate(lines):
        fence_match = fence_re.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            continue

        if in_fence:
            continue

        if start_idx is None:
            if start_re.match(line):
                start_idx = idx
        elif stop_re.match(line):
            return "\n".join(lines[start_idx:idx])

    if start_idx is None:
        raise AssertionError(
            f"Seção Markdown nível {level} correspondente a {heading_pattern!r} não encontrada."
        )
    return "\n".join(lines[start_idx:])


def _extract_fenced_blocks(section_text: str, lang: Optional[str] = None) -> List[str]:
    """Extrai blocos de código cercados (``` ou ~~~) de uma seção Markdown."""
    blocks: List[str] = []
    lines = section_text.splitlines()
    fence_re = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")

    in_fence = False
    fence_char = ""
    fence_len = 0
    block_lang = ""
    buf: List[str] = []

    for line in lines:
        match = fence_re.match(line)
        if match:
            marker = match.group(1)
            info = match.group(2).strip()
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                block_lang = info.split()[0].lower() if info else ""
                buf = []
                continue
            if marker[0] == fence_char and len(marker) >= fence_len and not info:
                if lang is None or block_lang == lang.lower():
                    blocks.append("\n".join(buf))
                in_fence = False
                fence_char = ""
                fence_len = 0
                block_lang = ""
                buf = []
                continue
        if in_fence:
            buf.append(line)

    return blocks


def _sentences_containing(text: str, needle: str) -> List[str]:
    """Divide texto normalizado em sentenças lógicas contendo `needle`."""
    return [chunk for chunk in re.split(r"(?<=[.!?])\s+", text) if needle in chunk]


def _extract_step_4_2(feature_builder_content: str) -> str:
    """Extrai especificamente a subseção 4.2 dentro do Step 4 de feature-builder/SKILL.md."""
    step_4 = _extract_markdown_section(
        feature_builder_content,
        r"Step\s+4:\s+Pre-flight\s+Dependency\s+and\s+Environment\s+Check",
        level=3,
    )
    match = re.search(
        r"^\*\*4\.2\s+[—-]\s+Validation\s+Environment\s+Pre-flight\s+Check\*\*",
        step_4,
        flags=re.MULTILINE,
    )
    if match is None:
        raise AssertionError(
            "Subseção '**4.2 — Validation Environment Pre-flight Check**' ausente no Step 4 de feature-builder/SKILL.md."
        )
    return step_4[match.start():]


class TestSDDContracts(unittest.TestCase):
    """Valida contratos SDD de capacidades, fallback via define_subagent e Apple/Xcode."""

    def test_model_selection_documents_tool_registry_capabilities(self) -> None:
        """TC06 (AC3): model-selection, wave-execution e feature-builder documentam capacidades e desvio."""
        # 1. skills/feature-builder/references/model-selection.md (Seção 2 e Seção 3)
        model_selection_text = _read_text(MODEL_SELECTION_PATH)

        section_2 = _extract_markdown_section(
            model_selection_text,
            r"2\.\s+Identificar\s+harness\s+e\s+capacidades",
            level=2,
        )
        section_2_plain = _plain_normalized(section_2)
        with self.subTest(doc=_rel(MODEL_SELECTION_PATH), section="Seção 2"):
            self.assertIn("subagentToolRegistry", section_2)
            for value in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(
                    value,
                    section_2,
                    f"Valor {value!r} de subagentToolRegistry ausente na Seção 2 de model-selection.md.",
                )
            self.assertIn("dynamicSubagentFallback", section_2)
            for value in DYNAMIC_SUBAGENT_FALLBACK_VALUES:
                self.assertIn(
                    value,
                    section_2,
                    f"Valor {value!r} de dynamicSubagentFallback ausente na Seção 2 de model-selection.md.",
                )
            self.assertRegex(
                section_2_plain,
                LITERAL_TOOL_REGISTRY_ERROR_RE,
                "Gatilho literal de erro de registro de ferramentas ausente na Seção 2 de model-selection.md.",
            )

        section_3 = _extract_markdown_section(
            model_selection_text,
            r"3\.\s+Apresentar\s+o\s+plano\s+e\s+continuar",
            level=2,
        )
        plan_blocks = _extract_fenced_blocks(section_3, lang="text")
        with self.subTest(doc=_rel(MODEL_SELECTION_PATH), section="Seção 3 (Plano Inicial)"):
            self.assertIn("subagentToolRegistry", section_3)
            self.assertIn("dynamicSubagentFallback", section_3)
            self.assertTrue(
                plan_blocks,
                "Bloco de exemplo do Plano Inicial (```text) ausente na Seção 3 de model-selection.md.",
            )
            plan_template = plan_blocks[0]
            self.assertIn("subagentToolRegistry", plan_template)
            for value in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(
                    value,
                    plan_template,
                    f"Valor {value!r} ausente no formato do Plano Inicial (Seção 3).",
                )
            self.assertIn("dynamicSubagentFallback", plan_template)
            for value in DYNAMIC_SUBAGENT_FALLBACK_VALUES:
                self.assertIn(
                    value,
                    plan_template,
                    f"Valor {value!r} ausente no formato do Plano Inicial (Seção 3).",
                )

        # 2. skills/feature-builder/references/wave-execution.md (checkpoint.md e ledger.json)
        wave_text = _read_text(WAVE_EXECUTION_PATH)

        checkpoint_section = _extract_markdown_section(
            wave_text,
            r"2\.2\s+Gatilho\s+de\s+Checkpoint",
            level=3,
        )
        checkpoint_blocks = _extract_fenced_blocks(checkpoint_section, lang="markdown")
        with self.subTest(doc=_rel(WAVE_EXECUTION_PATH), template="checkpoint.md"):
            self.assertTrue(
                checkpoint_blocks,
                "Template ```markdown de checkpoint.md ausente na Seção 2.2 de wave-execution.md.",
            )
            checkpoint_template = checkpoint_blocks[0]
            self.assertIn("subagentToolRegistry", checkpoint_template)
            self.assertIn("dynamicSubagentFallback", checkpoint_template)

        ledger_section = _extract_markdown_section(
            wave_text,
            r"3\.1\s+Ledger\s+por\s+Unidade",
            level=3,
        )
        ledger_blocks = _extract_fenced_blocks(ledger_section, lang="json")
        with self.subTest(doc=_rel(WAVE_EXECUTION_PATH), template="ledger.json"):
            self.assertTrue(
                ledger_blocks,
                "Template ```json de ledger.json ausente na Seção 3.1 de wave-execution.md.",
            )
            ledger_data: Dict[str, object] = json.loads(ledger_blocks[0])
            capabilities = ledger_data.get("capabilities")
            self.assertIsInstance(capabilities, dict)
            assert isinstance(capabilities, dict)
            self.assertIn("subagentToolRegistry", capabilities)
            self.assertIn(capabilities["subagentToolRegistry"], SUBAGENT_TOOL_REGISTRY_VALUES)
            self.assertIn("dynamicSubagentFallback", capabilities)
            self.assertIn(capabilities["dynamicSubagentFallback"], DYNAMIC_SUBAGENT_FALLBACK_VALUES)

            deviations = ledger_data.get("orchestration_deviations")
            self.assertIsInstance(deviations, list)
            assert isinstance(deviations, list)
            self.assertTrue(deviations, "orchestration_deviations no template de ledger.json não pode estar vazio.")
            first_deviation = deviations[0]
            self.assertIsInstance(first_deviation, dict)
            assert isinstance(first_deviation, dict)
            self.assertIn(
                "tool-registry-fallback",
                str(first_deviation.get("type", "")),
                "Enumeração orchestration_deviations[].type no ledger.json deve incluir tool-registry-fallback.",
            )

        deviations_section = _extract_markdown_section(
            wave_text,
            r"3\.2\s+Registro\s+Imediato\s+Obrigat[óo]rio\s+de\s+Desvios\s+de\s+Orquestra[çc][aã]o",
            level=3,
        )
        with self.subTest(doc=_rel(WAVE_EXECUTION_PATH), section="Seção 3.2"):
            self.assertIn("tool-registry-fallback", deviations_section)
            self.assertIn("reason", deviations_section)
            self.assertIn("requeue_opportunity", deviations_section)

        # 3. skills/feature-builder/SKILL.md (Relatório Final — Passo 10)
        feature_skill_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        step_10 = _extract_markdown_section(
            feature_skill_text,
            r"Step\s+10:\s+Final\s+Report",
            level=3,
        )
        report_blocks = _extract_fenced_blocks(step_10)
        with self.subTest(doc=_rel(FEATURE_BUILDER_SKILL_PATH), section="Step 10: Final Report"):
            self.assertTrue(
                report_blocks,
                "Template cercado do Relatório Final ausente no Passo 10 de feature-builder/SKILL.md.",
            )
            report_template = report_blocks[0]
            self.assertIn("subagentToolRegistry", report_template)
            self.assertIn("dynamicSubagentFallback", report_template)
            self.assertIn("Desvios de Orquestração", report_template)
            self.assertIn("tool-registry-fallback", report_template)

    def test_define_subagent_fallback_contract_in_skills_and_agents(self) -> None:
        """TC07 (AC4): contrato completo de fallback via define_subagent em skills e 3 árvores de agentes."""
        targets: List[Path] = [
            SPEC_BUILDER_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            PARALLEL_EXECUTION_PATH,
            *_agent_paths_for_slugs(FALLBACK_CONTRACT_AGENT_SLUGS),
        ]
        self.assertEqual(
            len(targets),
            12,
            "Esperados 3 documentos de skill/referência + 9 arquivos de agentes (3 slugs x 3 árvores).",
        )

        for path in targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                self.assertRegex(
                    plain,
                    LITERAL_TOOL_REGISTRY_ERROR_RE,
                    f"Gatilho literal 'unknown component: tool ... not found in registry' ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "define_subagent",
                    content,
                    f"Referência à primitiva define_subagent ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "EnableWriteTools",
                    content,
                    f"Configuração de EnableWriteTools ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_TRUE_RE,
                    f"Uso de EnableWriteTools com true ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_FALSE_RE,
                    f"Uso de EnableWriteTools com false ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    MODEL_INHERIT_RE,
                    f"Preservação de 'model: inherit' / herança de modelos ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CLEAN_CONTEXT_RE,
                    f"Exigência de janela limpa / contexto limpo ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CONCURRENCY_CAP_RE,
                    f"Limite min(max-workers, workerSlotCap|available_host_slots) ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "tool-registry-fallback",
                    content,
                    f"Tipo de desvio tool-registry-fallback ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "Desvios de Orquestração",
                    content,
                    f"Seção/referência Desvios de Orquestração ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    DEVIATION_LINK_RE,
                    f"Vínculo explícito entre tool-registry-fallback e Desvios de Orquestração ausente em {_rel(path)}.",
                )

    def test_define_subagent_forbids_inline_when_available(self) -> None:
        """TC08 (AC4): cláusula negativa proíbe degradar para inline quando define_subagent está disponível."""
        targets: List[Path] = [
            SPEC_BUILDER_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            PARALLEL_EXECUTION_PATH,
            *_agent_paths_for_slugs(FORBID_INLINE_AGENT_SLUGS),
        ]
        self.assertEqual(
            len(targets),
            6,
            "Esperados 3 documentos de skill/referência + 3 espelhos de sdd-builder.",
        )

        for path in targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                self.assertRegex(
                    plain,
                    FORBID_INLINE_WHEN_DEFINE_SUBAGENT_AVAILABLE_RE,
                    f"Cláusula negativa proibindo degradar/cair para inline quando define_subagent "
                    f"estiver disponível ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    REQUIRE_DEVIATION_REGISTRATION_RE,
                    f"Exigência de registrar tool-registry-fallback em Desvios de Orquestração "
                    f"ausente em {_rel(path)}.",
                )

    def test_fallback_distinguishes_single_project_and_solution_mode(self) -> None:
        """TC09 (AC5): fallback indisponível distingue single-project (controlado) de mode=solution (blocked)."""
        targets: List[Path] = [
            SPEC_BUILDER_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            PARALLEL_EXECUTION_PATH,
            *_agent_paths_for_slugs(MODE_DISTINCTION_AGENT_SLUGS),
        ]
        self.assertEqual(
            len(targets),
            9,
            "Esperados 3 documentos de skill/referência + 6 arquivos de agentes (sdd-builder e sdd-solution-builder x 3 árvores).",
        )

        for path in targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                # 1. Condição de indisponibilidade de define_subagent / dynamicSubagentFallback
                self.assertRegex(
                    plain,
                    UNAVAILABLE_FALLBACK_RE,
                    f"Condição de indisponibilidade de define_subagent/dynamicSubagentFallback "
                    f"ausente em {_rel(path)}.",
                )

                # 2. Comportamento em single-project: degradação controlada + registro em Desvios
                self.assertRegex(
                    plain,
                    SINGLE_PROJECT_CONTROLLED_DEGRADATION_RE,
                    f"Cláusula de degradação controlada para single-project ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "Desvios de Orquestração",
                    content,
                    f"Registro em Desvios de Orquestração ausente em {_rel(path)}.",
                )
                if not path.name.startswith("sdd-solution-builder"):
                    self.assertRegex(
                        plain,
                        SINGLE_PROJECT_DEVIATION_RE,
                        f"Registro obrigatório em Desvios de Orquestração na degradação single-project "
                        f"ausente em {_rel(path)}.",
                    )

                # 3. Comportamento em mode=solution: retorno obrigatório blocked + handoff estruturado + proibição de inline
                solution_clauses = [
                    clause
                    for clause in _sentences_containing(plain, "mode=solution")
                    if "blocked" in clause and "handoff estruturado" in clause
                ]
                self.assertTrue(
                    solution_clauses,
                    f"Cláusula de mode=solution exigindo retorno 'blocked' com 'handoff estruturado' "
                    f"ausente em {_rel(path)}.",
                )
                self.assertTrue(
                    any(SOLUTION_MODE_INLINE_FORBIDDEN_RE.search(clause) for clause in solution_clauses),
                    f"Cláusula de mode=solution proibindo execução inline no chat da solução "
                    f"ausente em {_rel(path)}.",
                )

    def test_xcode_derived_data_path_contract(self) -> None:
        """TC10 (AC6): contrato de -derivedDataPath explícito e compartilhado em work-unit e agentes Apple/testes."""
        # 1. Verifica presença de derived_data_path obrigatório na seção do Pacote Autocontido em work-unit
        work_unit_text = _read_text(WORK_UNIT_SKILL_PATH)
        packet_section = _extract_markdown_section(
            work_unit_text,
            r"Entrada\s+obrigat[óo]ria\s+\(Pacote\s+Autocontido\s+de\s+Unidade\)",
            level=2,
        )
        packet_plain = _plain_normalized(packet_section)
        with self.subTest(doc=_rel(WORK_UNIT_SKILL_PATH), section="Pacote Autocontido"):
            self.assertIn(
                "derived_data_path",
                packet_section,
                "Campo derived_data_path ausente na seção Pacote Autocontido de work-unit/SKILL.md.",
            )
            self.assertRegex(
                packet_plain,
                r"derived_data_path\s*\(obrigat[óo]rio",
                "Campo derived_data_path deve ser marcado como obrigatório para projetos Xcode em work-unit/SKILL.md.",
            )

        # 2. Valida o contrato completo em work-unit/SKILL.md + sdd-swift-specialist e sdd-test-specialist nas 3 árvores
        targets: List[Path] = [
            WORK_UNIT_SKILL_PATH,
            *_agent_paths_for_slugs(APPLE_XCODE_AGENT_SLUGS),
        ]
        self.assertEqual(
            len(targets),
            7,
            "Esperados 1 documento de skill (work-unit) + 6 arquivos de agentes (2 slugs x 3 árvores).",
        )

        for path in targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                self.assertIn(
                    "-derivedDataPath",
                    content,
                    f"Flag -derivedDataPath ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "derived_data_path",
                    content,
                    f"Campo derived_data_path do Pacote Autocontido ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "Pacote Autocontido",
                    plain,
                    f"Referência ao Pacote Autocontido ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    DERIVED_DATA_SHARED_CONTRACT_RE,
                    f"Exigência de -derivedDataPath explícito e idêntico compartilhado entre "
                    f"build/build-for-testing e test-without-building ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    DERIVED_DATA_FORBID_REUSE_RE,
                    f"Proibição de reaproveitamento silencioso de DerivedData distinto / "
                    f"test-without-building sem confirmação do mesmo caminho ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    DERIVED_DATA_ABORT_ON_DIVERGENCE_RE,
                    f"Determinação de abortar test-without-building e executar build-for-testing "
                    f"ou xcodebuild test completo no -derivedDataPath canônico ausente em {_rel(path)}.",
                )

    def test_macos_local_authentication_preflight_in_step_4_2(self) -> None:
        """TC11 (AC7): pré-checagem macOS no Passo 4.2 e nos agentes Swift/testes nas 3 árvores."""
        # 1. Passo 4.2 de skills/feature-builder/SKILL.md
        feature_skill_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        step_4_2 = _extract_step_4_2(feature_skill_text)
        step_4_2_plain = _plain_normalized(step_4_2)

        with self.subTest(doc=_rel(FEATURE_BUILDER_SKILL_PATH), section="Step 4.2"):
            self.assertRegex(
                step_4_2_plain,
                MACOS_SESSION_PREFLIGHT_RE,
                "Pré-checagem de sessão gráfica macOS ausente no Passo 4.2 de feature-builder/SKILL.md.",
            )
            self.assertRegex(
                step_4_2_plain,
                MACOS_UNLOCKED_SESSION_RE,
                "Exigência de pré-checagem de sessão gráfica macOS desbloqueada ausente no Passo 4.2.",
            )
            for marker in (
                "CGSSessionScreenIsLocked",
                "CGSessionCopyCurrentDictionary",
                "SecurityAgent",
                "ui_test_env_status",
                "soft-fail:local-auth-shield",
            ):
                self.assertIn(
                    marker,
                    step_4_2,
                    f"Marcador {marker!r} ausente no Passo 4.2 de feature-builder/SKILL.md.",
                )
            self.assertRegex(
                step_4_2_plain,
                LOCAL_AUTH_ERROR_RE,
                "Reconhecimento de LocalAuthentication Code=-4 ('System authentication is running') "
                "ausente no Passo 4.2 de feature-builder/SKILL.md.",
            )
            self.assertRegex(
                step_4_2_plain,
                ELEMENT_WINDOW_SHIELD_RE,
                "Reconhecimento de 'elementWindow < shield' ausente no Passo 4.2 de feature-builder/SKILL.md.",
            )
            self.assertRegex(
                step_4_2_plain,
                XCUITEST_SOFT_FAIL_RE,
                "Classificação de apenas XCUITest como Soft-fail ambiental ausente no Passo 4.2.",
            )
            self.assertRegex(
                step_4_2_plain,
                STEP_4_2_SOFT_FAIL_TRACKING_RE,
                "Registro de Soft-fail ambiental conhecido no Plano Inicial e ledger.json ausente no Passo 4.2.",
            )
            self.assertRegex(
                step_4_2_plain,
                UNIT_INTEGRATION_CONTINUITY_RE,
                "Continuidade integral das suítes unitárias e de integração (Swift Testing / XCTest) "
                "ausente no Passo 4.2 de feature-builder/SKILL.md.",
            )

        # 2. Agentes sdd-swift-specialist e sdd-test-specialist nas 3 árvores
        agent_targets = _agent_paths_for_slugs(APPLE_XCODE_AGENT_SLUGS)
        self.assertEqual(
            len(agent_targets),
            6,
            "Esperados 6 arquivos de agentes (sdd-swift-specialist e sdd-test-specialist x 3 árvores).",
        )

        for path in agent_targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                self.assertRegex(
                    plain,
                    MACOS_SESSION_PREFLIGHT_RE,
                    f"Pré-checagem de sessão gráfica macOS ausente em {_rel(path)}.",
                )
                for marker in (
                    "CGSSessionScreenIsLocked",
                    "CGSessionCopyCurrentDictionary",
                    "SecurityAgent",
                    "ui_test_env_status",
                    "soft-fail:local-auth-shield",
                    "Passo 4.2",
                ):
                    self.assertIn(
                        marker,
                        content,
                        f"Marcador {marker!r} ausente em {_rel(path)}.",
                    )
                self.assertRegex(
                    plain,
                    LOCAL_AUTH_ERROR_RE,
                    f"Reconhecimento de LocalAuthentication Code=-4 ('System authentication is running') "
                    f"ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ELEMENT_WINDOW_SHIELD_RE,
                    f"Reconhecimento de 'elementWindow < shield' ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    XCUITEST_SOFT_FAIL_RE,
                    f"Classificação de apenas XCUITest como Soft-fail ambiental ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    UNIT_INTEGRATION_CONTINUITY_RE,
                    f"Continuidade integral das suítes unitárias e de integração (Swift Testing / XCTest) "
                    f"ausente em {_rel(path)}.",
                )

    def test_macos_soft_fail_forbids_masking_e2e_as_passed(self) -> None:
        """TC12 (AC7): proíbe marcar E2E não executado como passed/✓ e exige comando xcodebuild reproduzível."""
        targets: List[Path] = [
            FEATURE_BUILDER_SKILL_PATH,
            WORK_UNIT_SKILL_PATH,
            *_agent_paths_for_slugs(APPLE_XCODE_AGENT_SLUGS),
        ]
        self.assertEqual(
            len(targets),
            8,
            "Esperados 2 documentos de skill (feature-builder, work-unit) + 6 arquivos de agentes (2 slugs x 3 árvores).",
        )

        for path in targets:
            with self.subTest(doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)

                self.assertIn(
                    "XCUITest",
                    content,
                    f"Referência explícita a XCUITest ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    FORBID_MASKING_E2E_AS_PASSED_RE,
                    f"Proibição explícita de marcar casos E2E (XCUITest) não executados como passed "
                    f"ou critérios de aceite dependentes como ✓ ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    REPRODUCIBLE_XCODEBUILD_COMMAND_RE,
                    f"Exigência de comando xcodebuild reproduzível com -derivedDataPath e "
                    f"-resultBundlePath para sessão gráfica desbloqueada ausente em {_rel(path)}.",
                )

        # Verifica também o template de Soft-fails no Relatório Final (Passo 10) de feature-builder/SKILL.md
        feature_skill_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        step_10 = _extract_markdown_section(
            feature_skill_text,
            r"Step\s+10:\s+Final\s+Report",
            level=3,
        )
        report_blocks = _extract_fenced_blocks(step_10)
        with self.subTest(doc=_rel(FEATURE_BUILDER_SKILL_PATH), section="Step 10 Soft-fails"):
            self.assertTrue(
                report_blocks,
                "Template cercado do Relatório Final ausente no Passo 10 de feature-builder/SKILL.md.",
            )
            report_template = report_blocks[0]
            self.assertIn("XCUITest", report_template)
            self.assertIn("xcodebuild", report_template)
            self.assertIn("-derivedDataPath", report_template)
            self.assertIn("-resultBundlePath", report_template)

    def test_cross_feature_integration_f01_f03_f04_f08(self) -> None:
        """TC16 e TC17 (AC3–AC7; Integração F01/F03/F04->F08): paridade, coerência e Apple/Xcode."""
        # =====================================================================
        # Bloco TC16 — Orquestração F01/F03/F04 -> F08
        # =====================================================================

        # 1. Paridade byte-a-byte dos corpos Markdown (após o segundo `---`) nas 3 árvores
        #    para os 6 agentes evoluídos na F08.
        self.assertEqual(
            len(F08_EVOLVED_AGENT_SLUGS),
            6,
            "Esperados exatamente 6 agentes evoluídos na F08.",
        )
        for slug in F08_EVOLVED_AGENT_SLUGS:
            canonical_path = PLUGIN_ROOT / "agents" / f"{slug}.md"
            copilot_path = PLUGIN_ROOT / "copilot-agents" / f"{slug}.agent.md"
            antigravity_path = PLUGIN_ROOT / "antigravity-agents" / f"{slug}.md"
            with self.subTest(tc="TC16", check="body_parity", agent=slug):
                canonical_body = _extract_markdown_body_bytes(canonical_path)
                copilot_body = _extract_markdown_body_bytes(copilot_path)
                antigravity_body = _extract_markdown_body_bytes(antigravity_path)

                self.assertEqual(
                    copilot_body,
                    canonical_body,
                    f"Divergência byte-a-byte no corpo Markdown entre {_rel(canonical_path)} "
                    f"e {_rel(copilot_path)}.",
                )
                self.assertEqual(
                    antigravity_body,
                    canonical_body,
                    f"Divergência byte-a-byte no corpo Markdown entre {_rel(canonical_path)} "
                    f"e {_rel(antigravity_path)}.",
                )

        # 2. Coerência terminológica cruzada entre skills, referências e agentes coordenadores
        spec_skill_text = _read_text(SPEC_BUILDER_SKILL_PATH)
        feature_skill_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        model_selection_text = _read_text(MODEL_SELECTION_PATH)
        parallel_execution_text = _read_text(PARALLEL_EXECUTION_PATH)
        wave_execution_text = _read_text(WAVE_EXECUTION_PATH)

        # 2a. Capacidades de registro/fallback presentes de forma coerente nas fontes canônicas
        capability_docs: Tuple[Tuple[Path, str], ...] = (
            (FEATURE_BUILDER_SKILL_PATH, feature_skill_text),
            (MODEL_SELECTION_PATH, model_selection_text),
            (PARALLEL_EXECUTION_PATH, parallel_execution_text),
            (WAVE_EXECUTION_PATH, wave_execution_text),
        )
        for path, text in capability_docs:
            with self.subTest(tc="TC16", check="capabilities_coherence", doc=_rel(path)):
                for token in (
                    "subagentToolRegistry",
                    "dynamicSubagentFallback",
                    "define_subagent",
                    "Desvios de Orquestração",
                ):
                    self.assertIn(
                        token,
                        text,
                        f"Termo canônico {token!r} ausente em {_rel(path)}.",
                    )

        # Valores canônicos de enum consistentes entre model-selection.md e wave-execution.md
        for path, text in (
            (MODEL_SELECTION_PATH, model_selection_text),
            (WAVE_EXECUTION_PATH, wave_execution_text),
        ):
            with self.subTest(tc="TC16", check="capability_enum_values", doc=_rel(path)):
                for value in SUBAGENT_TOOL_REGISTRY_VALUES:
                    self.assertIn(
                        value,
                        text,
                        f"Valor {value!r} de subagentToolRegistry ausente em {_rel(path)}.",
                    )
                for value in DYNAMIC_SUBAGENT_FALLBACK_VALUES:
                    self.assertIn(
                        value,
                        text,
                        f"Valor {value!r} de dynamicSubagentFallback ausente em {_rel(path)}.",
                    )

        # Passo 10 (Relatório Final) de feature-builder/SKILL.md alinha capacidades e desvio
        step_10 = _extract_markdown_section(
            feature_skill_text,
            r"Step\s+10:\s+Final\s+Report",
            level=3,
        )
        step_10_blocks = _extract_fenced_blocks(step_10)
        with self.subTest(tc="TC16", check="step_10_coherence", doc=_rel(FEATURE_BUILDER_SKILL_PATH)):
            self.assertTrue(
                step_10_blocks,
                "Template cercado do Relatório Final ausente no Passo 10 de feature-builder/SKILL.md.",
            )
            step_10_template = step_10_blocks[0]
            for token in (
                "subagentToolRegistry",
                "dynamicSubagentFallback",
                "tool-registry-fallback",
                "Desvios de Orquestração",
            ):
                self.assertIn(
                    token,
                    step_10_template,
                    f"Termo {token!r} ausente no template do Passo 10 de feature-builder/SKILL.md.",
                )

        # 2b. Coerência do protocolo de fallback e mapeamento de EnableWriteTools entre
        #     spec-builder, feature-builder, parallel-execution e wave-execution
        for path, text in (
            (SPEC_BUILDER_SKILL_PATH, spec_skill_text),
            (FEATURE_BUILDER_SKILL_PATH, feature_skill_text),
            (PARALLEL_EXECUTION_PATH, parallel_execution_text),
        ):
            plain = _plain_normalized(text)
            with self.subTest(tc="TC16", check="fallback_and_write_tools", doc=_rel(path)):
                for token in (
                    "dynamicSubagentFallback",
                    "tool-registry-fallback",
                    "define_subagent",
                    "EnableWriteTools",
                    "Desvios de Orquestração",
                ):
                    self.assertIn(
                        token,
                        text,
                        f"Termo de fallback {token!r} ausente em {_rel(path)}.",
                    )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_TRUE_RE,
                    f"Mapeamento EnableWriteTools=true ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_FALSE_RE,
                    f"Mapeamento EnableWriteTools=false ausente em {_rel(path)}.",
                )

        with self.subTest(tc="TC16", check="parallel_execution_worker_table"):
            for worker_name in (
                "spec-builder-worker",
                "prd-reviewer-worker",
                "<stack>-specialist-worker",
                "test-author-worker",
                "test-runner-worker",
                "diagnostic-readonly-worker",
                "diagnostic-shell-worker",
            ):
                self.assertIn(
                    worker_name,
                    parallel_execution_text,
                    f"Worker dinâmico padronizado {worker_name!r} ausente em parallel-execution.md.",
                )

        with self.subTest(tc="TC16", check="wave_execution_deviation_type"):
            self.assertIn(
                "tool-registry-fallback",
                wave_execution_text,
                "Tipo de desvio 'tool-registry-fallback' ausente em wave-execution.md.",
            )

        # 2c. Coerência nos agentes coordenadores nas 3 árvores (12 arquivos)
        coordinator_paths = _agent_paths_for_slugs(COORDINATOR_AGENT_SLUGS)
        self.assertEqual(
            len(coordinator_paths),
            12,
            "Esperados 12 arquivos de agentes coordenadores (4 slugs x 3 árvores).",
        )
        for path in coordinator_paths:
            with self.subTest(tc="TC16", check="coordinator_coherence", doc=_rel(path)):
                content = _read_text(path)
                plain = _plain_normalized(content)
                for token in (
                    "define_subagent",
                    "tool-registry-fallback",
                    "EnableWriteTools",
                    "Desvios de Orquestração",
                ):
                    self.assertIn(
                        token,
                        content,
                        f"Termo de orquestração {token!r} ausente em {_rel(path)}.",
                    )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_TRUE_RE,
                    f"Mapeamento EnableWriteTools=true ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ENABLE_WRITE_TOOLS_FALSE_RE,
                    f"Mapeamento EnableWriteTools=false ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    LITERAL_TOOL_REGISTRY_ERROR_RE,
                    f"Gatilho literal de erro de registro ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    MODEL_INHERIT_RE,
                    f"Preservação de model: inherit ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CONCURRENCY_CAP_RE,
                    f"Limite de concorrência ausente em {_rel(path)}.",
                )
                if path.name.startswith("sdd-feature-builder"):
                    self.assertIn(
                        "subagentToolRegistry",
                        content,
                        f"Capacidade 'subagentToolRegistry' ausente em {_rel(path)}.",
                    )
                    self.assertIn(
                        "dynamicSubagentFallback",
                        content,
                        f"Capacidade 'dynamicSubagentFallback' ausente em {_rel(path)}.",
                    )

        # 3. Documentação de empacotamento, fallback e verificação multi-host em sdd-builder/README.md
        readme_text = _read_text(README_PATH)
        with self.subTest(tc="TC16", check="readme_antigravity_and_multihost", doc=_rel(README_PATH)):
            for marker in (
                "Antigravity CLI",
                ".antigravity-plugin/plugin.json",
                "antigravity-agents/",
                "scripts/antigravity_packaging.py",
                "tests/",
                "--sync-agents",
                "--export-bundle",
                "--check --json",
                "define_subagent",
                "subagentToolRegistry",
                "dynamicSubagentFallback",
                "tool-registry-fallback",
                "EnableWriteTools",
                "npm run check && npm test",
            ):
                self.assertIn(
                    marker,
                    readme_text,
                    f"Documentação obrigatória {marker!r} ausente em {_rel(README_PATH)}.",
                )

        # =====================================================================
        # Bloco TC17 — Consistência Apple/Xcode (F04 -> F08)
        # =====================================================================
        step_4_2 = _extract_step_4_2(feature_skill_text)
        work_unit_text = _read_text(WORK_UNIT_SKILL_PATH)
        work_unit_packet = _extract_markdown_section(
            work_unit_text,
            r"Entrada\s+obrigat[óo]ria\s+\(Pacote\s+Autocontido\s+de\s+Unidade\)",
            level=2,
        )
        work_unit_apple = _extract_markdown_section(
            work_unit_text,
            r"Contrato\s+de\s+valida[çc][aã]o\s+Apple/Xcode",
            level=3,
        )

        # 1. Campos do Pacote Autocontido (derived_data_path e ui_test_env_status) alinhados
        #    entre Passo 4.2 de feature-builder/SKILL.md e work-unit/SKILL.md
        for label, text in (
            (f"{_rel(FEATURE_BUILDER_SKILL_PATH)}#Step4.2", step_4_2),
            (f"{_rel(WORK_UNIT_SKILL_PATH)}#PacoteAutocontido", work_unit_packet),
        ):
            with self.subTest(tc="TC17", check="packet_fields_alignment", doc=label):
                for marker in (
                    "derived_data_path",
                    "ui_test_env_status",
                    "ready",
                    "soft-fail:local-auth-shield",
                    "-derivedDataPath",
                    "xcodebuild",
                    CANONICAL_DERIVED_DATA_PATH,
                    CANONICAL_WAVE_DERIVED_DATA_PATH,
                ):
                    self.assertIn(
                        marker,
                        text,
                        f"Marcador Apple/Xcode {marker!r} ausente em {label}.",
                    )

        # 2. Consistência mútua completa entre Passo 4.2, work-unit (Apple/Xcode) e
        #    sdd-swift-specialist + sdd-test-specialist nas 3 árvores (8 documentos/seções)
        apple_contract_sources: List[Tuple[str, str]] = [
            (f"{_rel(FEATURE_BUILDER_SKILL_PATH)}#Step4.2", step_4_2),
            (f"{_rel(WORK_UNIT_SKILL_PATH)}#AppleXcode", work_unit_apple),
        ]
        apple_agent_paths = _agent_paths_for_slugs(APPLE_XCODE_AGENT_SLUGS)
        self.assertEqual(
            len(apple_agent_paths),
            6,
            "Esperados 6 arquivos de agentes Apple/Xcode (sdd-swift-specialist e sdd-test-specialist x 3 árvores).",
        )
        for path in apple_agent_paths:
            apple_contract_sources.append((_rel(path), _read_text(path)))

        for label, text in apple_contract_sources:
            plain = _plain_normalized(text)
            with self.subTest(tc="TC17", check="apple_xcode_mutual_consistency", doc=label):
                for marker in (
                    "xcodebuild",
                    "-derivedDataPath",
                    "derived_data_path",
                    "ui_test_env_status",
                    "soft-fail:local-auth-shield",
                    "XCUITest",
                ):
                    self.assertIn(
                        marker,
                        text,
                        f"Marcador Apple/Xcode {marker!r} ausente em {label}.",
                    )
                self.assertRegex(
                    plain,
                    LOCAL_AUTH_ERROR_RE,
                    f"Reconhecimento de LocalAuthentication Code=-4 ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    ELEMENT_WINDOW_SHIELD_RE,
                    f"Reconhecimento de 'elementWindow < shield' ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    XCUITEST_SOFT_FAIL_RE,
                    f"Classificação de XCUITest como Soft-fail ambiental ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    FORBID_MASKING_E2E_AS_PASSED_RE,
                    f"Proibição de mascarar E2E não executado como passed/✓ ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    REPRODUCIBLE_XCODEBUILD_COMMAND_RE,
                    f"Exigência de comando xcodebuild reproduzível com -derivedDataPath e "
                    f"-resultBundlePath ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    UNIT_INTEGRATION_CONTINUITY_RE,
                    f"Continuidade das suítes Swift Testing / XCTest não-UI ausente em {label}.",
                )

        # 3. Caminho canônico de DerivedData consistente nos agentes Apple/Xcode nas 3 árvores
        for path in apple_agent_paths:
            content = _read_text(path)
            with self.subTest(tc="TC17", check="canonical_derived_data_in_agents", doc=_rel(path)):
                self.assertIn(
                    CANONICAL_DERIVED_DATA_PATH,
                    content,
                    f"Caminho canônico de DerivedData ausente em {_rel(path)}.",
                )
                self.assertIn(
                    CANONICAL_WAVE_DERIVED_DATA_PATH,
                    content,
                    f"Caminho canônico de DerivedData (Wave Mode) ausente em {_rel(path)}.",
                )

        # 4. Orquestrador sdd-feature-builder nas 3 árvores alinha Passo 4.2 com os sinais macOS/Xcode
        for path in _agent_paths_for_slugs(("sdd-feature-builder",)):
            content = _read_text(path)
            with self.subTest(tc="TC17", check="feature_builder_agent_alignment", doc=_rel(path)):
                for marker in (
                    "Passo 4.2",
                    "xcodebuild",
                    "-derivedDataPath",
                    "LocalAuthentication Code=-4",
                    "elementWindow < shield",
                ):
                    self.assertIn(
                        marker,
                        content,
                        f"Referência Apple/Xcode {marker!r} ausente em {_rel(path)}.",
                    )


if __name__ == "__main__":
    unittest.main()
