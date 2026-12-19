"""Suíte de testes determinística para adaptação e override por harness (F10).

Cobre os casos de teste contratuais da feature F10 (TC01–TC08 e TC12)
utilizando exclusivamente Python 3.9+ stdlib e unittest.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"

MODEL_SELECTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "model-selection.md"
PARALLEL_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "parallel-execution.md"
WAVE_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "wave-execution.md"
WORK_UNIT_SKILL_PATH = SKILLS_DIR / "work-unit" / "SKILL.md"
SPEC_BUILDER_SKILL_PATH = SKILLS_DIR / "spec-builder" / "SKILL.md"
FEATURE_BUILDER_SKILL_PATH = SKILLS_DIR / "feature-builder" / "SKILL.md"
ORCHESTRATOR_SKILL_PATH = SKILLS_DIR / "orchestrator-builder" / "SKILL.md"
DAG_SCHEDULER_PATH = SKILLS_DIR / "orchestrator-builder" / "references" / "dag-scheduler.md"
README_PATH = PLUGIN_ROOT / "README.md"

AGENT_TREES: Tuple[Tuple[str, str], ...] = (
    ("agents", ".md"),
    ("copilot-agents", ".agent.md"),
    ("antigravity-agents", ".md"),
)

COORDINATOR_SLUGS: Tuple[str, ...] = (
    "sdd-builder",
    "sdd-solution-builder",
    "sdd-spec-builder",
    "sdd-feature-builder",
)

EXPECTED_AGENT_COUNT = 13
EXPECTED_SKILL_NAMES: Tuple[str, ...] = (
    "solution-builder",
    "orchestrator-builder",
    "prd-builder",
    "spec-builder",
    "feature-builder",
    "work-unit",
    "progress-tracker",
)

EXPECTED_PLUGIN_MANIFEST_DIRS: Set[str] = {
    ".claude-plugin",
    ".cursor-plugin",
    ".antigravity-plugin",
}

FORBIDDEN_CODEX_PI_DIRS: Tuple[str, ...] = (
    "codex-agents",
    ".codex-plugin",
    "codex",
    "pi-agents",
    ".pi-plugin",
    "pi",
)

SIX_HARNESS_PROFILES: Tuple[Tuple[str, str], ...] = (
    ("Antigravity Agy CLI", "antigravity-agy-cli"),
    ("Codex", "codex-native"),
    ("Claude Code", "claude-code-native"),
    ("OpenCode", "opencode-adapter"),
    ("Pi", "pi-native"),
    ("Agent do Grok Build", "grok-build-cursor-native"),
)
HARNESS_TOOL_PROFILE_VALUES: Tuple[str, ...] = tuple(
    profile for _, profile in SIX_HARNESS_PROFILES
)

READ_ONLY_SHELL_CAPABILITY_VALUES: Tuple[str, ...] = (
    "desacoplado",
    "acoplado-a-write-tools",
    "indisponível",
)

SUBAGENT_TOOL_REGISTRY_VALUES: Tuple[str, ...] = (
    "nativo-compatível",
    "incompatível-claude-tools",
    "silent-tool-starvation",
    "não-aplicável",
)

DEVIATION_ACTIONABILITY_VALUES: Tuple[str, ...] = (
    "user-action",
    "harness-limitation",
)

WRITER_WORKERS: Tuple[str, ...] = (
    "spec-builder-worker",
    "<stack>-specialist-worker",
    "test-author-worker",
)
PURE_READONLY_WORKERS: Tuple[str, ...] = (
    "prd-reviewer-worker",
    "diagnostic-readonly-worker",
)
IMMUTABLE_SHELL_WORKERS: Tuple[str, ...] = (
    "test-runner-worker",
    "diagnostic-shell-worker",
)
ALL_DYNAMIC_WORKERS: Tuple[str, ...] = (
    WRITER_WORKERS + PURE_READONLY_WORKERS + IMMUTABLE_SHELL_WORKERS
)
FORBIDDEN_COLLIDING_WORKERS: Tuple[str, ...] = (
    "test-specialist-worker",
    "diagnostic-worker",
)

EXECUTABLE_REQUEUE_COMMAND = (
    "python3 sdd-builder/scripts/antigravity_packaging.py "
    "--export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
)

FRONTMATTER_BYTES_RE = re.compile(
    rb"\A---[ \t]*\r?\n(?:.*?\r?\n)?---[ \t]*(?:\r?\n|\Z)",
    re.DOTALL,
)
FRONTMATTER_TEXT_RE = re.compile(
    r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)",
    re.DOTALL,
)

# Regexes contratuais da F10
LITERAL_MODE_A_ERROR_RE = re.compile(
    r"unknown component:\s*tool\b.{0,40}\bnot found in registry\b",
    re.IGNORECASE,
)
MODE_B_READ_FILE_STARVATION_RE = re.compile(
    r"(?:sem\s+(?:campo\s+)?tools:.{0,120}read_file"
    r"|silent-tool-starvation.{0,220}read_file)",
    re.IGNORECASE,
)
ABORT_INCOMPLETE_ATTEMPT_RE = re.compile(
    r"abort\w*\s+(?:imediatamente\s+)?a\s+tentativa\s+incompleta",
    re.IGNORECASE,
)
FORBID_INLINE_WHEN_DYNAMIC_AVAILABLE_RE = re.compile(
    r"(?:"
    r"(?:n[aã]o|proib\w*|nunca|sem)\s+[^.]{0,160}(?:degrad\w*|ca[ií]\w*|execut\w*)"
    r"[^.]{0,60}\binline\b[^.]{0,200}(?:define_subagent|primitiva\s+din[aâ]mica|dynamicSubagentFallback)"
    r"[^.]{0,80}(?:dispon[ií]vel|existir)"
    r"|"
    r"(?:define_subagent|primitiva\s+din[aâ]mica|dynamicSubagentFallback)"
    r"[^.]{0,100}(?:dispon[ií]vel|existir)[^.]{0,180}(?:n[aã]o|proib\w*|nunca|sem)"
    r"[^.]{0,80}(?:degrad\w*|ca[ií]\w*|execut\w*)[^.]{0,60}\binline\b"
    r"|"
    r"define_subagent.{0,2500}sem\s+degradar\s+para\s+execu[çc][aã]o\s+inline"
    r")",
    re.IGNORECASE,
)
UNAVAILABLE_DYNAMIC_FALLBACK_RE = re.compile(
    r"(?:dynamicSubagentFallback\s*=\s*indispon[ií]vel|define_subagent[^.]{0,100}indispon[ií]vel)",
    re.IGNORECASE,
)
UNAVAILABLE_READONLY_SHELL_RE = re.compile(
    r"readOnlyShellCapability\s*=\s*indispon[ií]vel",
    re.IGNORECASE,
)
SINGLE_PROJECT_CONTROLLED_DEGRADATION_RE = re.compile(
    r"(?:"
    r"single-project[^.]{0,180}degrada[çc][aã]o[^.]{0,40}controlada"
    r"|"
    r"degrada[çc][aã]o[^.]{0,40}controlada[^.]{0,80}single-project"
    r")",
    re.IGNORECASE,
)
SOLUTION_MODE_BLOCKED_HANDOFF_RE = re.compile(
    r"mode=solution[^.]{0,220}\bblocked\b[^.]{0,120}handoff\s+estruturado"
    r"[^.]{0,80}nova\s+sess[aã]o\s+isolada",
    re.IGNORECASE,
)
SOLUTION_MODE_NO_INLINE_RE = re.compile(
    r"(?:sem\s+executar\s+inline|nunca\s+execut\w*\s+inline|n[aã]o\s+execut\w*\s+inline)",
    re.IGNORECASE,
)
SEPARATE_DEVIATIONS_RE = re.compile(
    r"(?:"
    r"readonly-shell-elevation[^.]{0,140}separad\w*[^.]{0,80}tool-registry-fallback"
    r"|"
    r"separ\w*[^.]{0,120}(?:readonly-shell-elevation[^.]{0,80}tool-registry-fallback"
    r"|tool-registry-fallback[^.]{0,80}readonly-shell-elevation)"
    r"|"
    r"tool-registry-fallback[^.]{0,180}separad\w*[^.]{0,80}readonly-shell-elevation"
    r")",
    re.IGNORECASE,
)
COUPLED_SHELL_RE = re.compile(
    r"readOnlyShellCapability\s*=\s*acoplado-a-write-tools",
    re.IGNORECASE,
)
PRE_POST_AUDIT_RE = re.compile(
    r"(?:auditoria\s+pr[ée]/p[óo]s-unidade|pr[ée]-unidade.{0,220}p[óo]s-unidade)",
    re.IGNORECASE,
)
CHECKSUM_STAT_RE = re.compile(
    r"(?:checksum/stat|checksum\s+SHA-256\s*/\s*stat|checksum\s+SHA-256.{0,40}stat)",
    re.IGNORECASE,
)
MUTATION_DETECTED_RE = re.compile(
    r"(?:criad\w*,?\s+modificad\w*\s+ou\s+removid\w*|cria,\s*modifica\s+ou\s+remove)"
    r"[^.]{0,80}working\s+tree",
    re.IGNORECASE,
)
INVALIDATE_UNIT_FAILED_RE = re.compile(
    r"invalid\w*\s+imediatamente\s+a\s+unidade\s+como\s+failed",
    re.IGNORECASE,
)
BLOCK_PHASE_APPROVAL_RE = re.compile(
    r"bloque\w*\s+a\s+aprova[çc][aã]o\s+da\s+fase",
    re.IGNORECASE,
)
NO_BLIND_RESET_HARD_RE = re.compile(
    r"(?:nunca|sem)\s+[^.]{0,40}git\s+reset\s+--hard\s+cego",
    re.IGNORECASE,
)
EXPORT_BUNDLE_OCCURRENCE_RE = re.compile(
    r"(?:python3\s+)?(?:[\w./-]+/)?antigravity_packaging\.py\s+--export-bundle[^\n`'\"]*"
)
TRUNCATED_SCRIPTS_EXPORT_RE = re.compile(
    r"(?<!sdd-builder/)scripts/antigravity_packaging\.py\s+--export-bundle"
)
TOOLS_FRONTMATTER_KEY_RE = re.compile(r"^\s*tools\s*:", re.MULTILINE)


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


def _parse_markdown_table_rows(section_text: str) -> List[List[str]]:
    """Extrai linhas de dados (excluindo cabeçalho e separador) de tabelas Markdown."""
    rows: List[List[str]] = []
    in_table = False
    header_seen = False
    separator_seen = False

    for raw_line in section_text.splitlines():
        line = raw_line.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [
                cell.replace(r"\|", "|").strip()
                for cell in re.split(r"(?<!\\)\|", line[1:-1])
            ]
            if not in_table:
                in_table = True
                header_seen = True
                separator_seen = False
                continue
            if header_seen and not separator_seen:
                if all(re.fullmatch(r":?-{3,}:?", c.replace(" ", "")) for c in cells):
                    separator_seen = True
                    continue
            if separator_seen:
                rows.append(cells)
        else:
            in_table = False
            header_seen = False
            separator_seen = False

    return rows


def _extract_body_bytes(raw: bytes, path: Path) -> bytes:
    """Remove o frontmatter YAML inicial e retorna o corpo Markdown em bytes."""
    match = FRONTMATTER_BYTES_RE.match(raw)
    if match is None:
        raise AssertionError(
            f"Frontmatter YAML delimitado por '---' ausente ou malformado em {_rel(path)}."
        )
    return raw[match.end():]


def _coordinator_paths() -> List[Path]:
    """Retorna os 12 caminhos dos 4 agentes coordenadores nas 3 árvores físicas."""
    paths: List[Path] = []
    for tree_dir, suffix in AGENT_TREES:
        for slug in COORDINATOR_SLUGS:
            paths.append(PLUGIN_ROOT / tree_dir / f"{slug}{suffix}")
    return paths


def _all_plugin_markdown_files() -> List[Path]:
    """Retorna todos os arquivos Markdown em skills/, nas 3 árvores de agentes e README.md."""
    files: List[Path] = []
    files.extend(sorted(SKILLS_DIR.rglob("*.md")))
    for tree_dir, suffix in AGENT_TREES:
        files.extend(sorted((PLUGIN_ROOT / tree_dir).glob(f"*{suffix}")))
    files.append(README_PATH)
    return files


class TestHarnessAdaptationContracts(unittest.TestCase):
    """Valida contratos determinísticos de adaptação e override por harness (F10: TC01–TC08, TC12)."""

    def test_six_harnesses_and_new_capabilities_in_model_selection(self) -> None:
        """TC01 (AC1): cobertura explícita dos 6 harnesses executores e das novas capacidades operacionais."""
        model_sel_text = _read_text(MODEL_SELECTION_PATH)
        feature_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        orch_text = _read_text(ORCHESTRATOR_SKILL_PATH)

        # 1. model-selection.md — Seção 2 (8 capacidades + matriz dos 6 harnesses)
        sec_2 = _extract_markdown_section(
            model_sel_text,
            r"2\.\s+Identificar\s+harness\s+e\s+capacidades",
            level=2,
        )
        matrix_sec = _extract_markdown_section(
            sec_2,
            r"Matriz\s+unificada\s+de\s+detec[çc][aã]o",
            level=3,
        )
        matrix_rows = _parse_markdown_table_rows(matrix_sec)
        with self.subTest(doc=_rel(MODEL_SELECTION_PATH), check="six_harnesses_matrix"):
            self.assertEqual(
                len(matrix_rows),
                6,
                f"Esperadas exatamente 6 linhas na matriz de harnesses; encontradas {len(matrix_rows)}.",
            )
            for harness_name, profile_id in SIX_HARNESS_PROFILES:
                matching = [
                    row
                    for row in matrix_rows
                    if harness_name in row[0] and profile_id in row[2]
                ]
                self.assertEqual(
                    len(matching),
                    1,
                    f"Harness {harness_name!r} com perfil {profile_id!r} deve aparecer exatamente uma vez na matriz.",
                )
            grok_row = [row for row in matrix_rows if "Agent do Grok Build" in row[0]][0]
            self.assertIn(
                "Cursor",
                grok_row[0],
                "Linha de 'Agent do Grok Build' deve referenciar explicitamente 'Cursor' (antigo Cursor).",
            )

        # Capacidades na tabela da Seção 2
        cap_rows = _parse_markdown_table_rows(sec_2.split("### Matriz", 1)[0])
        cap_map: Dict[str, str] = {
            row[0].strip("` "): row[1] for row in cap_rows if len(row) >= 2
        }
        with self.subTest(doc=_rel(MODEL_SELECTION_PATH), check="eight_capabilities"):
            for required_cap in (
                "cleanContextParam",
                "workerSlotCap",
                "contextTelemetry",
                "sessionRollover",
                "subagentToolRegistry",
                "dynamicSubagentFallback",
                "harnessToolProfile",
                "readOnlyShellCapability",
            ):
                self.assertIn(
                    required_cap,
                    cap_map,
                    f"Capacidade obrigatória {required_cap!r} ausente na tabela da Seção 2.",
                )

            # readOnlyShellCapability declara exatamente os 3 valores permitidos
            shell_desc = cap_map["readOnlyShellCapability"]
            allowed_match = re.search(r"Valores\s+permitidos:\s*([^.]+)\.", shell_desc)
            self.assertIsNotNone(
                allowed_match,
                "Descrição de readOnlyShellCapability deve declarar 'Valores permitidos: ...'.",
            )
            shell_values = re.findall(r"`([^`]+)`", allowed_match.group(1))
            self.assertEqual(
                shell_values,
                list(READ_ONLY_SHELL_CAPABILITY_VALUES),
                "readOnlyShellCapability deve declarar exatamente os 3 valores canônicos.",
            )

            # subagentToolRegistry inclui silent-tool-starvation sem remover os anteriores
            reg_desc = cap_map["subagentToolRegistry"]
            for reg_val in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(
                    reg_val,
                    reg_desc,
                    f"Valor {reg_val!r} ausente na definição de subagentToolRegistry.",
                )

            # harnessToolProfile lista os 6 perfis
            profile_desc = cap_map["harnessToolProfile"]
            for profile_id in HARNESS_TOOL_PROFILE_VALUES:
                self.assertIn(
                    profile_id,
                    profile_desc,
                    f"Perfil {profile_id!r} ausente na definição de harnessToolProfile.",
                )

        # 2. model-selection.md — Seção 3 (Plano Inicial)
        sec_3 = _extract_markdown_section(
            model_sel_text,
            r"3\.\s+Apresentar\s+o\s+plano\s+e\s+continuar",
            level=2,
        )
        sec_3_blocks = _extract_fenced_blocks(sec_3, lang="text")
        with self.subTest(doc=_rel(MODEL_SELECTION_PATH), check="initial_plan_section_3"):
            self.assertTrue(sec_3_blocks, "Exemplo do Plano Inicial ausente na Seção 3.")
            plan_block = sec_3_blocks[0]
            self.assertIn("harnessToolProfile", sec_3)
            self.assertIn("readOnlyShellCapability", sec_3)
            self.assertIn("harnessToolProfile=", plan_block)
            self.assertIn("readOnlyShellCapability=", plan_block)
            for profile_id in HARNESS_TOOL_PROFILE_VALUES:
                self.assertIn(profile_id, plan_block)
            for shell_val in READ_ONLY_SHELL_CAPABILITY_VALUES:
                self.assertIn(shell_val, plan_block)
            for reg_val in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(reg_val, plan_block)

        # 3. feature-builder/SKILL.md — Passo 5.1 (Plano Inicial) e Passo 10 (Relatório Final)
        step_5 = _extract_markdown_section(
            feature_text,
            r"Step\s+5:\s+Stack\s+Detection",
            level=3,
        )
        step_10 = _extract_markdown_section(
            feature_text,
            r"Step\s+10:\s+Final\s+Report",
            level=3,
        )
        with self.subTest(doc=_rel(FEATURE_BUILDER_SKILL_PATH), check="step_5_1_and_10"):
            for harness_name, _ in SIX_HARNESS_PROFILES:
                self.assertIn(
                    harness_name,
                    step_5,
                    f"Harness {harness_name!r} ausente no Passo 5.1 de feature-builder/SKILL.md.",
                )
            self.assertIn("Cursor", step_5)
            for section_name, section_text in (("Step 5.1", step_5), ("Step 10", step_10)):
                self.assertIn(
                    "harnessToolProfile",
                    section_text,
                    f"harnessToolProfile ausente em {section_name} de feature-builder/SKILL.md.",
                )
                self.assertIn(
                    "readOnlyShellCapability",
                    section_text,
                    f"readOnlyShellCapability ausente em {section_name} de feature-builder/SKILL.md.",
                )
                for shell_val in READ_ONLY_SHELL_CAPABILITY_VALUES:
                    self.assertIn(
                        shell_val,
                        section_text,
                        f"Valor {shell_val!r} de readOnlyShellCapability ausente em {section_name}.",
                    )
                for reg_val in SUBAGENT_TOOL_REGISTRY_VALUES:
                    self.assertIn(
                        reg_val,
                        section_text,
                        f"Valor {reg_val!r} de subagentToolRegistry ausente em {section_name}.",
                    )

        # 4. orchestrator-builder/SKILL.md — Seções 1.3, 1.4 e Passo 4
        orch_1_3 = _extract_markdown_section(
            orch_text,
            r"1\.3\s+Capacidades\s+do\s+Harness",
            level=3,
        )
        orch_1_4 = _extract_markdown_section(
            orch_text,
            r"1\.4\s+Plano\s+Inicial\s+Consolidado",
            level=3,
        )
        orch_p4 = _extract_markdown_section(
            orch_text,
            r"Passo\s+4:\s+Relat[óo]rio\s+Final\s+Consolidado",
            level=2,
        )
        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="sections_1_3_1_4_step_4"):
            for harness_name, profile_id in SIX_HARNESS_PROFILES:
                self.assertIn(harness_name, orch_1_3)
                self.assertIn(profile_id, orch_1_3)
            self.assertIn("Cursor", orch_1_3)
            for shell_val in READ_ONLY_SHELL_CAPABILITY_VALUES:
                self.assertIn(shell_val, orch_1_3)
            for reg_val in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(reg_val, orch_1_3)
            for sec_label, sec_body in (("1.4", orch_1_4), ("Passo 4", orch_p4)):
                self.assertIn(
                    "harnessToolProfile",
                    sec_body,
                    f"harnessToolProfile ausente na seção {sec_label} de orchestrator-builder/SKILL.md.",
                )
                self.assertIn(
                    "readOnlyShellCapability",
                    sec_body,
                    f"readOnlyShellCapability ausente na seção {sec_label} de orchestrator-builder/SKILL.md.",
                )

    def test_no_extra_agent_or_codex_pi_physical_dirs(self) -> None:
        """TC02 (AC1, AC7): exatamente 13 agentes nas 3 árvores e zero diretórios físicos novos para Codex ou Pi."""
        slug_sets: Dict[str, Set[str]] = {}
        for tree_dir, suffix in AGENT_TREES:
            tree_path = PLUGIN_ROOT / tree_dir
            with self.subTest(check="agent_tree", tree=tree_dir):
                self.assertTrue(
                    tree_path.is_dir(),
                    f"Diretório físico de agentes ausente: {tree_dir}/.",
                )
                all_md = sorted(tree_path.glob("*.md"))
                matched = sorted(tree_path.glob(f"sdd-*{suffix}"))
                self.assertEqual(
                    len(all_md),
                    EXPECTED_AGENT_COUNT,
                    f"Esperados exatamente {EXPECTED_AGENT_COUNT} arquivos .md em {tree_dir}/; "
                    f"encontrados {len(all_md)}: {[p.name for p in all_md]}.",
                )
                self.assertEqual(
                    len(matched),
                    EXPECTED_AGENT_COUNT,
                    f"Esperados exatamente {EXPECTED_AGENT_COUNT} agentes sdd-*{suffix} em {tree_dir}/; "
                    f"encontrados {len(matched)}.",
                )
                slug_sets[tree_dir] = {
                    p.name[: -len(suffix)] for p in matched
                }

        with self.subTest(check="synchronized_13_slugs"):
            self.assertEqual(
                slug_sets["agents"],
                slug_sets["copilot-agents"],
                "Conjunto de slugs diverge entre agents/ e copilot-agents/.",
            )
            self.assertEqual(
                slug_sets["agents"],
                slug_sets["antigravity-agents"],
                "Conjunto de slugs diverge entre agents/ e antigravity-agents/.",
            )

        # Ausência de diretórios físicos dedicados para Codex ou Pi
        with self.subTest(check="no_codex_or_pi_physical_dirs"):
            for forbidden in FORBIDDEN_CODEX_PI_DIRS:
                self.assertFalse(
                    (PLUGIN_ROOT / forbidden).exists(),
                    f"Diretório físico proibido encontrado no plugin: {forbidden}.",
                )
            for entry in PLUGIN_ROOT.iterdir():
                if not entry.is_dir():
                    continue
                lower = entry.name.lower()
                self.assertNotIn(
                    "codex",
                    lower,
                    f"Diretório físico inesperado relacionado ao Codex encontrado: {entry.name}.",
                )
                self.assertNotIn(
                    "pi-plugin",
                    lower,
                    f"Diretório físico inesperado relacionado ao Pi encontrado: {entry.name}.",
                )
                self.assertNotIn(
                    "pi-agents",
                    lower,
                    f"Diretório físico inesperado relacionado ao Pi encontrado: {entry.name}.",
                )

        # Exatamente os 5 empacotamentos físicos existentes e as 7 skills compartilhadas
        with self.subTest(check="five_physical_packages_and_seven_skills"):
            dot_plugin_dirs = {
                p.name
                for p in PLUGIN_ROOT.iterdir()
                if p.is_dir() and p.name.endswith("-plugin")
            }
            self.assertEqual(
                dot_plugin_dirs,
                EXPECTED_PLUGIN_MANIFEST_DIRS,
                f"Diretórios .*-plugin devem ser exatamente {sorted(EXPECTED_PLUGIN_MANIFEST_DIRS)}; "
                f"encontrados {sorted(dot_plugin_dirs)}.",
            )
            for manifest_rel in (
                ".claude-plugin/plugin.json",
                ".cursor-plugin/plugin.json",
                ".antigravity-plugin/plugin.json",
                ".plugin/plugin.json",
                "plugin.json",
                "opencode/package.json",
            ):
                self.assertTrue(
                    (PLUGIN_ROOT / manifest_rel).is_file(),
                    f"Empacotamento físico obrigatório ausente: {manifest_rel}.",
                )

            skill_dirs = sorted(
                p.name
                for p in SKILLS_DIR.iterdir()
                if p.is_dir() and (p / "SKILL.md").is_file()
            )
            self.assertEqual(
                set(skill_dirs),
                set(EXPECTED_SKILL_NAMES),
                f"Skills compartilhadas devem ser exatamente {sorted(EXPECTED_SKILL_NAMES)}; "
                f"encontradas {skill_dirs}.",
            )

    def test_runtime_incompatibility_modes_a_and_b_resolution(self) -> None:
        """TC03 (AC2): trata deterministicamente Modo A (rejeição explícita) e Modo B (silent-tool-starvation) sem degradar para inline."""
        targets: List[Path] = [
            PARALLEL_EXECUTION_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            SPEC_BUILDER_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            WORK_UNIT_SKILL_PATH,
        ] + _coordinator_paths()

        for path in targets:
            text = _read_text(path)
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path)):
                # Modo A: rejeição explícita de registro
                self.assertIn("Modo A", plain, f"Modo A ausente em {_rel(path)}.")
                self.assertIn(
                    "incompatível-claude-tools",
                    plain,
                    f"Valor 'incompatível-claude-tools' ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    LITERAL_MODE_A_ERROR_RE,
                    f"Gatilho literal do Modo A ausente em {_rel(path)}.",
                )

                # Modo B: ausência silenciosa de ferramentas (silent-tool-starvation)
                self.assertIn("Modo B", plain, f"Modo B ausente em {_rel(path)}.")
                self.assertIn(
                    "silent-tool-starvation",
                    plain,
                    f"Valor 'silent-tool-starvation' ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    MODE_B_READ_FILE_STARVATION_RE,
                    f"Descrição do Modo B (worker sem tools: instanciado apenas com read_file) ausente em {_rel(path)}.",
                )

                # Recuperação determinística: abortar tentativa incompleta + define_subagent / override
                self.assertRegex(
                    plain,
                    ABORT_INCOMPLETE_ATTEMPT_RE,
                    f"Instrução de abortar a tentativa incompleta ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "define_subagent",
                    plain,
                    f"Primitiva define_subagent ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "override",
                    plain.lower(),
                    f"Referência a override por harness ausente em {_rel(path)}.",
                )

                # Proibição de degradação inline quando a primitiva dinâmica estiver disponível
                self.assertRegex(
                    plain,
                    FORBID_INLINE_WHEN_DYNAMIC_AVAILABLE_RE,
                    f"Proibição explícita de degradar para inline com primitiva dinâmica disponível ausente em {_rel(path)}.",
                )

        # Contrato específico do worker em work-unit/SKILL.md para Modo B
        work_unit_text = _read_text(WORK_UNIT_SKILL_PATH)
        work_unit_plain = _plain_normalized(work_unit_text)
        with self.subTest(doc=_rel(WORK_UNIT_SKILL_PATH), check="worker_mode_b_blocked_protocol"):
            self.assertIn("Status: blocked", work_unit_plain)
            self.assertIn("ferramentas disponíveis", work_unit_plain)
            self.assertIn("ferramentas ausentes", work_unit_plain)

    def test_unavailable_dynamic_fallback_single_vs_solution_mode(self) -> None:
        """TC04 (AC2, F06): indisponibilidade de primitiva dinâmica ou shell distingue single-project de mode=solution."""
        core_docs: List[Path] = [
            PARALLEL_EXECUTION_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            SPEC_BUILDER_SKILL_PATH,
        ] + _coordinator_paths()

        shell_aware_docs: Set[Path] = {
            PARALLEL_EXECUTION_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            WORK_UNIT_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
        }
        for tree_dir, suffix in AGENT_TREES:
            for slug in ("sdd-builder", "sdd-solution-builder", "sdd-feature-builder"):
                shell_aware_docs.add(PLUGIN_ROOT / tree_dir / f"{slug}{suffix}")

        for path in core_docs:
            text = _read_text(path)
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path)):
                self.assertRegex(
                    plain,
                    UNAVAILABLE_DYNAMIC_FALLBACK_RE,
                    f"Cenário de indisponibilidade de define_subagent/dynamicSubagentFallback ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "single-project",
                    plain,
                    f"Distinção para single-project ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    SINGLE_PROJECT_CONTROLLED_DEGRADATION_RE,
                    f"Degradação controlada para single-project ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "Desvios de Orquestração",
                    plain,
                    f"Registro obrigatório em Desvios de Orquestração ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "mode=solution",
                    plain,
                    f"Distinção para mode=solution ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    SOLUTION_MODE_BLOCKED_HANDOFF_RE,
                    f"Retorno obrigatório blocked com handoff estruturado para nova sessão isolada em mode=solution ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    SOLUTION_MODE_NO_INLINE_RE,
                    f"Proibição explícita de execução inline em mode=solution ausente em {_rel(path)}.",
                )

        for path in sorted(shell_aware_docs):
            plain = _plain_normalized(_read_text(path))
            with self.subTest(doc=_rel(path), check="readonly_shell_unavailable"):
                self.assertRegex(
                    plain,
                    UNAVAILABLE_READONLY_SHELL_RE,
                    f"Tratamento de readOnlyShellCapability=indisponível ausente em {_rel(path)}.",
                )

        # orchestrator-builder/SKILL.md reforça escopo exclusivamente single-project quando indisponível
        orch_1_5 = _extract_markdown_section(
            _read_text(ORCHESTRATOR_SKILL_PATH),
            r"1\.5\s+Protocolo\s+Oficial\s+de\s+Fallback",
            level=3,
        )
        orch_1_5_plain = _plain_normalized(orch_1_5)
        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="single_project_only_degradation"):
            self.assertIn("nunca em mode=solution", orch_1_5_plain)
            self.assertIn("tool-registry-fallback", orch_1_5_plain)
            self.assertIn("readonly-shell-elevation", orch_1_5_plain)
            self.assertIn("inline-unit", orch_1_5_plain)

    def test_dynamic_worker_separation_zero_name_collision(self) -> None:
        """TC05 (AC3): separação formal de workers dinâmicos no define_subagent com zero colisão de nomes."""
        parallel_text = _read_text(PARALLEL_EXECUTION_PATH)
        table_sec = _extract_markdown_section(
            parallel_text,
            r"Mapeamento\s+Padronizado\s+de\s+Workers\s+Din[aâ]micos",
            level=3,
        )
        rows = _parse_markdown_table_rows(table_sec)

        with self.subTest(doc=_rel(PARALLEL_EXECUTION_PATH), check="canonical_table_zero_collision"):
            self.assertEqual(
                len(rows),
                len(ALL_DYNAMIC_WORKERS),
                f"Esperadas exatamente {len(ALL_DYNAMIC_WORKERS)} linhas na tabela canônica de workers; "
                f"encontradas {len(rows)}.",
            )
            worker_names = [row[2].strip("` ") for row in rows]
            self.assertEqual(
                len(worker_names),
                len(set(worker_names)),
                f"Colisão de nomes detectada na tabela de workers dinâmicos: {worker_names}.",
            )
            self.assertEqual(
                set(worker_names),
                set(ALL_DYNAMIC_WORKERS),
                f"Conjunto de workers dinâmicos diverge do esperado: {worker_names}.",
            )

            by_worker: Dict[str, List[str]] = {
                row[2].strip("` "): row for row in rows
            }

            # 1. Leitura pura: prd-reviewer-worker e diagnostic-readonly-worker com EnableWriteTools=false
            for worker in PURE_READONLY_WORKERS:
                row = by_worker[worker]
                self.assertIn("Leitura Pura", _plain_normalized(row[0]))
                self.assertEqual(row[3].strip("` "), "[]")
                self.assertEqual(row[4].strip("` ").lower(), "false")

            # 2. Escritores: spec-builder-worker, <stack>-specialist-worker, test-author-worker com EnableWriteTools=true
            for worker in WRITER_WORKERS:
                row = by_worker[worker]
                self.assertIn("Escritor", _plain_normalized(row[0]))
                self.assertEqual(row[4].strip("` ").lower(), "true")
            self.assertIn("test-authoring", _plain_normalized(by_worker["test-author-worker"][1]))
            self.assertIn(
                "Exclusivo para autoria",
                _plain_normalized(by_worker["test-author-worker"][5]),
            )

            # 3. Execução shell imutável: test-runner-worker e diagnostic-shell-worker
            for worker, expected_role in (
                ("test-runner-worker", "test-execution"),
                ("diagnostic-shell-worker", "diagnostic"),
            ):
                row = by_worker[worker]
                self.assertIn("Execução Shell Imutável", _plain_normalized(row[0]))
                self.assertIn(expected_role, _plain_normalized(row[1]))
                self.assertEqual(row[3].strip("` "), "[]")
                write_rule = _plain_normalized(row[4])
                self.assertIn("false", write_rule.lower())
                self.assertIn("desacoplado", write_rule)
                self.assertIn("true", write_rule.lower())
                self.assertIn("acoplado-a-write-tools", write_rule)
                guard = _plain_normalized(row[5])
                self.assertIn("auditoria pré/pós-unidade", guard)
                self.assertIn("readonly-shell-elevation", guard)
            self.assertIn(
                "Exclusivo para execução",
                _plain_normalized(by_worker["test-runner-worker"][5]),
            )
            self.assertIn(
                "Exclusivo para sondagens",
                _plain_normalized(by_worker["diagnostic-shell-worker"][5]),
            )

        # Consistência dos novos nomes separados nas demais skills e agentes coordenadores
        full_worker_docs: List[Path] = [
            FEATURE_BUILDER_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            README_PATH,
        ]
        for tree_dir, suffix in AGENT_TREES:
            for slug in ("sdd-builder", "sdd-solution-builder", "sdd-feature-builder"):
                full_worker_docs.append(PLUGIN_ROOT / tree_dir / f"{slug}{suffix}")

        for path in full_worker_docs:
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="all_seven_workers_present"):
                for worker in ALL_DYNAMIC_WORKERS:
                    self.assertIn(
                        worker,
                        text,
                        f"Worker dinâmico sem colisão {worker!r} ausente em {_rel(path)}.",
                    )

        # spec-builder e sdd-spec-builder usam spec-builder-worker e prd-reviewer-worker
        spec_docs: List[Path] = [SPEC_BUILDER_SKILL_PATH] + [
            PLUGIN_ROOT / tree_dir / f"sdd-spec-builder{suffix}"
            for tree_dir, suffix in AGENT_TREES
        ]
        for path in spec_docs:
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="spec_workers_present"):
                self.assertIn("spec-builder-worker", text)
                self.assertIn("prd-reviewer-worker", text)

        # work-unit/SKILL.md separa os 5 workers de execução/autoria/diagnóstico
        work_unit_text = _read_text(WORK_UNIT_SKILL_PATH)
        with self.subTest(doc=_rel(WORK_UNIT_SKILL_PATH), check="work_unit_workers_present"):
            for worker in (
                "<stack>-specialist-worker",
                "test-author-worker",
                "test-runner-worker",
                "diagnostic-readonly-worker",
                "diagnostic-shell-worker",
            ):
                self.assertIn(worker, work_unit_text)

        # Zero ocorrências residuais dos nomes ambíguos/colididos em todos os documentos ativos
        for path in _all_plugin_markdown_files():
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="no_colliding_legacy_worker_names"):
                for forbidden_worker in FORBIDDEN_COLLIDING_WORKERS:
                    self.assertNotIn(
                        forbidden_worker,
                        text,
                        f"Nome legado colidido {forbidden_worker!r} encontrado em {_rel(path)}.",
                    )

    def test_deviation_taxonomy_separates_readonly_shell_elevation(self) -> None:
        """TC06 (AC4): taxonomia de desvios separa readonly-shell-elevation de tool-registry-fallback com unit_id, actionability e parse JSON estrito."""
        taxonomy_docs: Tuple[Path, ...] = (
            WAVE_EXECUTION_PATH,
            PARALLEL_EXECUTION_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            SPEC_BUILDER_SKILL_PATH,
        )

        for path in taxonomy_docs:
            text = _read_text(path)
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path), check="deviation_taxonomy_and_fields"):
                self.assertIn("readonly-shell-elevation", plain)
                self.assertIn("tool-registry-fallback", plain)
                self.assertRegex(
                    plain,
                    SEPARATE_DEVIATIONS_RE,
                    f"Separação formal entre readonly-shell-elevation e tool-registry-fallback ausente em {_rel(path)}.",
                )
                self.assertIn("unit_id", plain)
                self.assertIn("actionability", plain)
                for act_val in DEVIATION_ACTIONABILITY_VALUES:
                    self.assertIn(
                        act_val,
                        plain,
                        f"Valor de actionability {act_val!r} ausente em {_rel(path)}.",
                    )

        # Templates de checkpoint.md (wave-execution.md e dag-scheduler.md)
        for path, heading_re, level in (
            (WAVE_EXECUTION_PATH, r"2\.2\s+Gatilho\s+de\s+Checkpoint", 3),
            (DAG_SCHEDULER_PATH, r"6\.2\s+Template\s+Estendido\s+de\s+`?checkpoint\.md`?", 3),
        ):
            sec = _extract_markdown_section(_read_text(path), heading_re, level=level)
            md_blocks = _extract_fenced_blocks(sec, lang="markdown")
            with self.subTest(doc=_rel(path), check="checkpoint_template"):
                self.assertTrue(md_blocks, f"Template Markdown de checkpoint.md ausente em {_rel(path)}.")
                tpl = md_blocks[0]
                self.assertIn("harnessToolProfile", tpl)
                self.assertIn("readOnlyShellCapability", tpl)
                self.assertIn("## Desvios de Orquestração Registrados", tpl)
                self.assertIn("<unit_id>", tpl)
                self.assertIn("actionability", tpl)
                self.assertIn("user-action|harness-limitation", tpl)

        # Templates de Relatório Final (feature-builder/SKILL.md Passo 10 e orchestrator-builder/SKILL.md Passo 4)
        fb_step_10 = _extract_markdown_section(
            _read_text(FEATURE_BUILDER_SKILL_PATH),
            r"Step\s+10:\s+Final\s+Report",
            level=3,
        )
        fb_blocks = _extract_fenced_blocks(fb_step_10)
        with self.subTest(doc=_rel(FEATURE_BUILDER_SKILL_PATH), check="final_report_template"):
            self.assertTrue(fb_blocks, "Template do Relatório Final ausente no Passo 10.")
            report_tpl = fb_blocks[0]
            self.assertIn("harnessToolProfile", report_tpl)
            self.assertIn("readOnlyShellCapability", report_tpl)
            self.assertIn("### Desvios de Orquestração", report_tpl)
            self.assertIn("<unit_id>", report_tpl)
            self.assertIn("tool-registry-fallback", report_tpl)
            self.assertIn("readonly-shell-elevation", report_tpl)
            self.assertIn("actionability", report_tpl)
            self.assertIn("user-action", report_tpl)
            self.assertIn("harness-limitation", report_tpl)

        orch_step_4 = _extract_markdown_section(
            _read_text(ORCHESTRATOR_SKILL_PATH),
            r"Passo\s+4:\s+Relat[óo]rio\s+Final\s+Consolidado",
            level=2,
        )
        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="final_report_section"):
            self.assertIn("readonly-shell-elevation", orch_step_4)
            self.assertIn("tool-registry-fallback", orch_step_4)
            self.assertIn("unit_id", orch_step_4)
            self.assertIn("actionability", orch_step_4)
            self.assertIn("user-action", orch_step_4)
            self.assertIn("harness-limitation", orch_step_4)

        # Parse estrito json.loads de TODOS os blocos ```json em wave-execution.md e dag-scheduler.md
        for path, min_blocks in (
            (WAVE_EXECUTION_PATH, 2),
            (DAG_SCHEDULER_PATH, 1),
        ):
            json_blocks = _extract_fenced_blocks(_read_text(path), lang="json")
            self.assertGreaterEqual(
                len(json_blocks),
                min_blocks,
                f"Esperados pelo menos {min_blocks} bloco(s) ```json em {_rel(path)}; "
                f"encontrados {len(json_blocks)}.",
            )
            for idx, raw_block in enumerate(json_blocks):
                with self.subTest(doc=_rel(path), json_block_index=idx):
                    try:
                        payload = json.loads(raw_block)
                    except json.JSONDecodeError as exc:
                        self.fail(
                            f"Bloco JSON #{idx} inválido em {_rel(path)}: {exc}"
                        )
                    self.assertIsInstance(payload, dict)

                    # Capacidades obrigatórias
                    caps = payload.get("capabilities")
                    self.assertIsInstance(
                        caps,
                        dict,
                        f"Campo 'capabilities' ausente no bloco JSON #{idx} de {_rel(path)}.",
                    )
                    self.assertIn(
                        caps.get("harnessToolProfile"),
                        HARNESS_TOOL_PROFILE_VALUES,
                        f"harnessToolProfile inválido em {_rel(path)} bloco #{idx}: {caps.get('harnessToolProfile')!r}.",
                    )
                    self.assertIn(
                        caps.get("readOnlyShellCapability"),
                        READ_ONLY_SHELL_CAPABILITY_VALUES,
                        f"readOnlyShellCapability inválido em {_rel(path)} bloco #{idx}: {caps.get('readOnlyShellCapability')!r}.",
                    )
                    self.assertIn(
                        caps.get("subagentToolRegistry"),
                        SUBAGENT_TOOL_REGISTRY_VALUES,
                        f"subagentToolRegistry inválido em {_rel(path)} bloco #{idx}: {caps.get('subagentToolRegistry')!r}.",
                    )

                    # Desvios de orquestração
                    deviations = payload.get("orchestration_deviations")
                    self.assertIsInstance(deviations, list)
                    self.assertGreaterEqual(
                        len(deviations),
                        2,
                        f"Bloco JSON #{idx} de {_rel(path)} deve exemplificar tool-registry-fallback e readonly-shell-elevation.",
                    )
                    seen_types: Set[str] = set()
                    for dev in deviations:
                        self.assertIsInstance(dev, dict)
                        for req_key in (
                            "timestamp",
                            "type",
                            "unit_id",
                            "actionability",
                            "reason",
                            "requeue_opportunity",
                        ):
                            val = dev.get(req_key)
                            self.assertIsInstance(
                                val,
                                str,
                                f"Campo obrigatório {req_key!r} ausente ou não string em desvio de {_rel(path)} bloco #{idx}.",
                            )
                            self.assertTrue(
                                val.strip(),
                                f"Campo obrigatório {req_key!r} vazio em desvio de {_rel(path)} bloco #{idx}.",
                            )
                        dev_type = dev["type"]
                        seen_types.add(dev_type)
                        self.assertIn(
                            dev["actionability"],
                            DEVIATION_ACTIONABILITY_VALUES,
                            f"actionability inválido ({dev['actionability']!r}) em {_rel(path)} bloco #{idx}.",
                        )
                        if dev_type == "readonly-shell-elevation":
                            self.assertEqual(
                                dev["actionability"],
                                "harness-limitation",
                                f"readonly-shell-elevation deve usar actionability='harness-limitation' em {_rel(path)} bloco #{idx}.",
                            )
                        if dev_type == "tool-registry-fallback":
                            self.assertEqual(
                                dev["actionability"],
                                "user-action",
                                f"Exemplo de tool-registry-fallback de bundle deve usar actionability='user-action' em {_rel(path)} bloco #{idx}.",
                            )
                            self.assertEqual(
                                dev["requeue_opportunity"],
                                EXECUTABLE_REQUEUE_COMMAND,
                                f"requeue_opportunity de tool-registry-fallback deve ser o comando executável completo em {_rel(path)} bloco #{idx}.",
                            )

                    self.assertIn("tool-registry-fallback", seen_types)
                    self.assertIn("readonly-shell-elevation", seen_types)

    def test_pre_post_working_tree_audit_protocol_for_coupled_shell(self) -> None:
        """TC07 (AC5): auditoria pré/pós-unidade do working tree sob acoplado-a-write-tools e invalidação imediata como failed em mutação."""
        audit_docs: Tuple[Path, ...] = (
            PARALLEL_EXECUTION_PATH,
            WORK_UNIT_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            WAVE_EXECUTION_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
        )

        for path in audit_docs:
            text = _read_text(path)
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path)):
                self.assertRegex(
                    plain,
                    COUPLED_SHELL_RE,
                    f"Condição readOnlyShellCapability=acoplado-a-write-tools ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "write_files: []",
                    text,
                    f"Contrato write_files: [] ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    PRE_POST_AUDIT_RE,
                    f"Exigência de auditoria pré/pós-unidade ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "git status --porcelain=v1",
                    text,
                    f"Comando 'git status --porcelain=v1' ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CHECKSUM_STAT_RE,
                    f"Captura de checksum/stat do working tree ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "<git-common-dir>/sdd-runs/<run-id>/artifacts/",
                    text,
                    f"Referência à exclusão do diretório externo de artefatos da Camada 1 ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    MUTATION_DETECTED_RE,
                    f"Regra de detecção de arquivo criado, modificado ou removido no working tree ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    INVALIDATE_UNIT_FAILED_RE,
                    f"Regra de invalidação imediata da unidade como failed ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "caminhos violadores",
                    plain,
                    f"Registro obrigatório dos caminhos violadores ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "readonly-shell-elevation",
                    plain,
                    f"Registro obrigatório de readonly-shell-elevation ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "harness-limitation",
                    plain,
                    f"Classificação actionability=harness-limitation ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "ledger.json",
                    plain,
                    f"Persistência do evento de auditoria em ledger.json ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    BLOCK_PHASE_APPROVAL_RE,
                    f"Bloqueio da aprovação da fase em caso de mutação ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    NO_BLIND_RESET_HARD_RE,
                    f"Proibição de git reset --hard cego na reconciliação ausente em {_rel(path)}.",
                )

    def test_executable_requeue_opportunity_command_everywhere(self) -> None:
        """TC08 (AC7): todos os exemplos de requeue_opportunity usam o comando executável completo sem formas truncadas."""
        required_docs: List[Path] = [
            PARALLEL_EXECUTION_PATH,
            WAVE_EXECUTION_PATH,
            SPEC_BUILDER_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            README_PATH,
        ] + _coordinator_paths()

        for path in required_docs:
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="full_command_present"):
                self.assertIn(
                    EXECUTABLE_REQUEUE_COMMAND,
                    text,
                    f"Comando executável completo de requeue_opportunity ausente em {_rel(path)}.",
                )

        # Varrer todos os arquivos Markdown em skills/, nas 3 árvores de agentes e README.md
        total_matches = 0
        for path in _all_plugin_markdown_files():
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="no_truncated_export_bundle"):
                self.assertIsNone(
                    TRUNCATED_SCRIPTS_EXPORT_RE.search(text),
                    f"Forma truncada antiga 'scripts/antigravity_packaging.py --export-bundle' encontrada em {_rel(path)}.",
                )
                for match in EXPORT_BUNDLE_OCCURRENCE_RE.finditer(text):
                    total_matches += 1
                    matched_cmd = match.group(0).strip()
                    self.assertTrue(
                        matched_cmd.startswith(EXECUTABLE_REQUEUE_COMMAND),
                        f"Ocorrência incompleta de --export-bundle em {_rel(path)}: {matched_cmd!r}. "
                        f"Esperado: {EXECUTABLE_REQUEUE_COMMAND!r}.",
                    )

        self.assertGreaterEqual(
            total_matches,
            len(required_docs),
            f"Esperadas ao menos {len(required_docs)} ocorrências do comando completo; encontradas {total_matches}.",
        )

    def test_cross_feature_coherence_skills_and_coordinators(self) -> None:
        """TC12 (AC1–AC5, AC7, integração F01/F03/F04/F05/F06/F08/F09 -> F10): coerência ponta a ponta entre skills, coordenadores nas 3 árvores e README.md."""
        # 1. Paridade byte-a-byte dos corpos Markdown dos 4 coordenadores nas 3 árvores (F01/F05/F06/F08 -> F10)
        for slug in COORDINATOR_SLUGS:
            claude_path = PLUGIN_ROOT / "agents" / f"{slug}.md"
            copilot_path = PLUGIN_ROOT / "copilot-agents" / f"{slug}.agent.md"
            antigravity_path = PLUGIN_ROOT / "antigravity-agents" / f"{slug}.md"

            claude_body = _extract_body_bytes(claude_path.read_bytes(), claude_path)
            copilot_body = _extract_body_bytes(copilot_path.read_bytes(), copilot_path)
            antigravity_body = _extract_body_bytes(
                antigravity_path.read_bytes(), antigravity_path
            )

            with self.subTest(coordinator=slug, check="byte_for_byte_body_parity"):
                self.assertEqual(
                    copilot_body,
                    claude_body,
                    f"Corpo Markdown de {_rel(copilot_path)} diverge byte-a-byte de {_rel(claude_path)}.",
                )
                self.assertEqual(
                    antigravity_body,
                    claude_body,
                    f"Corpo Markdown de {_rel(antigravity_path)} diverge byte-a-byte de {_rel(claude_path)}.",
                )

            # Perfis Antigravity dos coordenadores preservam ausência de campo tools: (F08)
            ag_text = _read_text(antigravity_path)
            fm_match = FRONTMATTER_TEXT_RE.match(ag_text)
            self.assertIsNotNone(fm_match, f"Frontmatter ausente em {_rel(antigravity_path)}.")
            with self.subTest(coordinator=slug, check="antigravity_no_tools_field"):
                self.assertIsNone(
                    TOOLS_FRONTMATTER_KEY_RE.search(fm_match.group(1)),
                    f"Campo 'tools:' proibido encontrado no frontmatter de {_rel(antigravity_path)}.",
                )

        # 2. Coerência terminológica cruzada entre features F03/F04/F05/F06/F08/F09 -> F10
        shared_f10_terms: Tuple[str, ...] = (
            "harnessToolProfile",
            "readOnlyShellCapability",
            "silent-tool-starvation",
            "readonly-shell-elevation",
            "tool-registry-fallback",
            "actionability",
            "unit_id",
            "user-action",
            "harness-limitation",
            EXECUTABLE_REQUEUE_COMMAND,
        )
        cross_feature_docs: List[Path] = [
            PARALLEL_EXECUTION_PATH,
            WAVE_EXECUTION_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
        ]
        for tree_dir, suffix in AGENT_TREES:
            for slug in ("sdd-builder", "sdd-solution-builder", "sdd-feature-builder"):
                cross_feature_docs.append(PLUGIN_ROOT / tree_dir / f"{slug}{suffix}")

        for path in cross_feature_docs:
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="cross_feature_terminology"):
                for term in shared_f10_terms:
                    self.assertIn(
                        term,
                        text,
                        f"Termo canônico {term!r} da F10 ausente em {_rel(path)}.",
                    )

        # Integração F03 (spec-builder e sdd-spec-builder nas 3 árvores)
        for path in [SPEC_BUILDER_SKILL_PATH] + [
            PLUGIN_ROOT / tree_dir / f"sdd-spec-builder{suffix}"
            for tree_dir, suffix in AGENT_TREES
        ]:
            text = _read_text(path)
            with self.subTest(doc=_rel(path), check="f03_integration_terms"):
                for term in (
                    "silent-tool-starvation",
                    "spec-builder-worker",
                    "prd-reviewer-worker",
                    "tool-registry-fallback",
                    "unit_id",
                    "actionability",
                    EXECUTABLE_REQUEUE_COMMAND,
                ):
                    self.assertIn(
                        term,
                        text,
                        f"Termo de integração F03->F10 {term!r} ausente em {_rel(path)}.",
                    )

        # Integração F06 (sdd-solution-builder nas 3 árvores preserva bloqueio sem inline em mode=solution)
        for tree_dir, suffix in AGENT_TREES:
            sol_path = PLUGIN_ROOT / tree_dir / f"sdd-solution-builder{suffix}"
            sol_plain = _plain_normalized(_read_text(sol_path))
            with self.subTest(doc=_rel(sol_path), check="f06_solution_isolation_invariant"):
                self.assertRegex(sol_plain, SOLUTION_MODE_BLOCKED_HANDOFF_RE)
                self.assertRegex(sol_plain, SOLUTION_MODE_NO_INLINE_RE)

        # 3. Documentação completa em sdd-builder/README.md
        readme_text = _read_text(README_PATH)
        readme_plain = _plain_normalized(readme_text)
        with self.subTest(doc=_rel(README_PATH), check="readme_f10_documentation"):
            for harness_name, profile_id in SIX_HARNESS_PROFILES:
                self.assertIn(harness_name, readme_text)
                self.assertIn(profile_id, readme_text)
            self.assertIn("Cursor", readme_text)
            self.assertIn("6 harnesses executores", readme_plain)
            self.assertIn("5 empacotamentos físicos", readme_plain)
            self.assertIn("13 agentes sincronizados", readme_plain)
            self.assertIn("sem 14º agente nem diretórios físicos extras para Codex ou Pi", readme_plain)
            for term in shared_f10_terms:
                self.assertIn(term, readme_text)
            for shell_val in READ_ONLY_SHELL_CAPABILITY_VALUES:
                self.assertIn(shell_val, readme_text)
            for worker in ALL_DYNAMIC_WORKERS:
                self.assertIn(worker, readme_text)
            self.assertIn("git status --porcelain=v1", readme_text)
            self.assertRegex(readme_plain, CHECKSUM_STAT_RE)
            self.assertIn("--install", readme_text)
            self.assertIn("--check-installed", readme_text)
            self.assertIn("staging temporário", readme_plain)
            self.assertIn("pós-validação", readme_plain)
            self.assertIn("AGY003", readme_text)
            self.assertIn("test_harness_adaptation.py", readme_text)


if __name__ == "__main__":
    unittest.main()
