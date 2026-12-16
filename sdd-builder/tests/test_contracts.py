"""Suíte de testes determinística para contratos SDD de capacidades e fallback.

Cobre inicialmente os casos de teste da Fase 2 da feature F08 (TC06, TC07, TC08 e TC09)
utilizando exclusivamente Python 3.9+ stdlib e unittest, estruturada para expansão nas
Fases 3 e 4.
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

AGENT_TREES: Tuple[Tuple[str, str], ...] = (
    ("agents", ".md"),
    ("copilot-agents", ".agent.md"),
    ("antigravity-agents", ".md"),
)

SUBAGENT_TOOL_REGISTRY_VALUES: Tuple[str, ...] = (
    "nativo-compatível",
    "incompatível-claude-tools",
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


def _rel(path: Path) -> str:
    """Retorna o caminho relativo à raiz do plugin para mensagens concisas."""
    return path.relative_to(PLUGIN_ROOT).as_posix()


def _read_text(path: Path) -> str:
    """Lê arquivo Markdown em UTF-8 garantindo sua existência."""
    if not path.is_file():
        raise AssertionError(f"Arquivo esperado não encontrado: {_rel(path)}")
    return path.read_text(encoding="utf-8")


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


class TestSDDContracts(unittest.TestCase):
    """Valida os contratos SDD de capacidades de registro e fallback via define_subagent."""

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


if __name__ == "__main__":
    unittest.main()
