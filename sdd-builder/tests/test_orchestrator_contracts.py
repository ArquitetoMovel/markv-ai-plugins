"""Suíte de testes determinística para contratos do orchestrator-builder (F09 / F10 TC14).

Cobre os casos de teste contratuais da feature F09 (TC01–TC12) e a regressão
contratual alinhada à F10 (TC14) utilizando exclusivamente Python 3.9+ stdlib e unittest.
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"

ORCHESTRATOR_SKILL_DIR = SKILLS_DIR / "orchestrator-builder"
ORCHESTRATOR_SKILL_PATH = ORCHESTRATOR_SKILL_DIR / "SKILL.md"
DAG_SCHEDULER_PATH = ORCHESTRATOR_SKILL_DIR / "references" / "dag-scheduler.md"
SPEC_BUILDER_SKILL_PATH = SKILLS_DIR / "spec-builder" / "SKILL.md"
FEATURE_BUILDER_SKILL_PATH = SKILLS_DIR / "feature-builder" / "SKILL.md"
MODEL_SELECTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "model-selection.md"
PARALLEL_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "parallel-execution.md"
WAVE_EXECUTION_PATH = SKILLS_DIR / "feature-builder" / "references" / "wave-execution.md"
WORK_UNIT_SKILL_PATH = SKILLS_DIR / "work-unit" / "SKILL.md"
SOLUTION_BUILDER_SKILL_PATH = SKILLS_DIR / "solution-builder" / "SKILL.md"
PROGRESS_TRACKER_SKILL_PATH = SKILLS_DIR / "progress-tracker" / "SKILL.md"
README_PATH = PLUGIN_ROOT / "README.md"

CLAUDE_SDD_BUILDER_PATH = PLUGIN_ROOT / "agents" / "sdd-builder.md"
COPILOT_SDD_BUILDER_PATH = PLUGIN_ROOT / "copilot-agents" / "sdd-builder.agent.md"
ANTIGRAVITY_SDD_BUILDER_PATH = PLUGIN_ROOT / "antigravity-agents" / "sdd-builder.md"

PROGRESS_TRACKER_STATUSES: Tuple[str, ...] = (
    "todo",
    "in-progress",
    "done",
)
CLAUDE_CODE_FORBIDDEN_TOOLS: Tuple[str, ...] = (
    "Read",
    "Glob",
    "Grep",
    "Write",
    "Edit",
    "Bash",
    "Task",
    "WebFetch",
    "WebSearch",
    "NotebookEdit",
)

AGENT_TREE_GLOBS: Tuple[Tuple[str, str], ...] = (
    ("agents", "sdd-*.md"),
    ("copilot-agents", "sdd-*.agent.md"),
    ("antigravity-agents", "sdd-*.md"),
)
EXPECTED_AGENT_COUNT = 13

DAG_STATES: Tuple[str, ...] = (
    "queued",
    "spec_running",
    "spec_ready",
    "dev_running",
    "integrating",
    "verifying",
    "done",
    "blocked",
)
WIP_PRIORITY_ORDER: Tuple[str, ...] = (
    "verifying",
    "integrating",
    "dev_running",
    "spec_ready",
    "spec_running",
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
DYNAMIC_SUBAGENT_FALLBACK_VALUES: Tuple[str, ...] = (
    "disponível (define_subagent)",
    "disponível (<primitiva>)",
    "indisponível",
)
DEVIATION_ACTIONABILITY_VALUES: Tuple[str, ...] = (
    "user-action",
    "harness-limitation",
)
EXECUTABLE_REQUEUE_COMMAND = (
    "python3 sdd-builder/scripts/antigravity_packaging.py "
    "--export-bundle ~/.gemini/config/plugins/sdd-builder-plugin --force"
)
WORK_UNIT_ROLES: Tuple[str, ...] = (
    "implementation",
    "integration",
    "test-authoring",
    "test-execution",
    "diagnostic",
)

LAYER1_RUN_PATH = "<git-common-dir>/sdd-runs/<run-id>/"

FRONTMATTER_RE = re.compile(
    r"\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)",
    re.DOTALL,
)
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")

# Regexes contratuais (TC01–TC08)
SINGLE_PROJECT_SCOPE_RE = re.compile(
    r"(?:projeto\s+[úu]nico|[úu]nico\s+reposit[óo]rio)",
    re.IGNORECASE,
)
FORBID_MODE_SOLUTION_IN_DESC_RE = re.compile(
    r"(?:nunca|n[aã]o)\s+[^.]{0,80}mode=solution",
    re.IGNORECASE,
)
STEP_ZERO_BEFORE_READ_RE = re.compile(
    r"antes\s+de\s+ler\s+docs/PRD\.md[^.]{0,140}(?:muta[çc][aã]o|escrita)",
    re.IGNORECASE,
)
NEUTRAL_DIR_REFUSE_RE = re.compile(
    r"Diret[óo]rio\s+neutro[^|]{0,140}\|\s*Recusar[^|]{0,140}sdd-solution-builder",
    re.IGNORECASE,
)
MODE_SOLUTION_REFUSE_RE = re.compile(
    r"(?:mode=solution[^|]{0,60}pedido\s+multiprojeto|pedido\s+multiprojeto[^|]{0,60}mode=solution)"
    r"[^|]{0,40}\|\s*Recusar",
    re.IGNORECASE,
)
FORBID_SUB_ORCHESTRATOR_SOLUTION_RE = re.compile(
    r"(?:nunca|n[aã]o)\s+atua\w*\s+como\s+sub-orquestrador\s+(?:dentro\s+de|de)\s+mode=solution",
    re.IGNORECASE,
)
FORBID_TWO_COORDINATORS_RE = re.compile(
    r"(?:nem|n[aã]o|nunca)[^.]{0,40}dois\s+coordenadores\s+globais\s+concorrentes",
    re.IGNORECASE,
)
PARTICIPANT_DEFAULT_REDIRECT_RE = re.compile(
    r"SEM\s+escopo\s+local\s+expl[íi]cito[^|]{0,40}\|\s*Redirecionar\s+por\s+padr[aã]o[^|]{0,80}sdd-solution-builder",
    re.IGNORECASE,
)
LOCAL_ONLY_READ_ONLY_RE = re.compile(
    r"(?:ler|l[êe])\s+(?:docs/solutions/<id>/)?solution\.json[^.]{0,60}somente\s+leitura"
    r"|somente\s+leitura[^.]{0,100}docs/solutions/<id>/solution\.json",
    re.IGNORECASE,
)
LOCAL_ONLY_FORBID_EDIT_SOLUTIONS_RE = re.compile(
    r"(?:proibir|proibido)[^.]{0,100}(?:edi[çc][aã]o|tocar|criar,\s*editar)[^.]{0,80}docs/solutions/",
    re.IGNORECASE,
)
LOCAL_ONLY_BLOCK_EXTERNAL_PROVIDER_RE = re.compile(
    r"(?:marcar?\s+como\s+blocked[^.]{0,100}provider\s+externo\s+pendente[^.]{0,40}projectId:Fxx"
    r"|provider\s+externo\s+estiver\s+pendente[^.]{0,80}marca\s+\w+\s+como\s+blocked[^.]{0,120}projectId:Fxx)",
    re.IGNORECASE,
)
FLAT_SCHEDULER_RE = re.compile(
    r"(?:flat\s+scheduler|agendador\s+DAG\s+plano)",
    re.IGNORECASE,
)
FORBID_NESTED_SUBORCHESTRATORS_RE = re.compile(
    r"(?:nunca|n[aã]o|proibido)[^.]{0,40}despach\w*[^.]{0,20}sdd-spec-builder"
    r"[^.]{0,30}(?:ou|nem)\s+sdd-feature-builder[^.]{0,40}sub-orquestradores",
    re.IGNORECASE,
)
CONCURRENCY_CAP_RE = re.compile(
    r"min\(\s*max-workers\s*,\s*workerSlotCap\s*\)"
)
SLOT_RECYCLING_RE = re.compile(
    r"(?:recicl\w*\s+(?:de\s+slot|o\s+slot|seu\s+slot)|reciclagem\s+estrita\s+por\s+unidade)",
    re.IGNORECASE,
)
FORBID_WORKER_REUSE_RE = re.compile(
    r"proibid[ao]\s+(?:a\s+)?reutiliza\w*\s+(?:um\s+|de\s+)?worker\s+entre\s+features\s+ou\s+entre\s+pap[ée]is",
    re.IGNORECASE,
)
WIP_PRIORITY_INLINE_RE = re.compile(
    r"verifying\s*>\s*integrating\s*>\s*dev_running\s*>\s*spec_ready\s*>\s*spec_running"
)
SPEC_BARRIER_DEPS_DONE_RE = re.compile(
    r"(?:deps\(Fx\)[^.]{0,80}done[^.]{0,60}(?:integrad\w*\s+(?:na\s+branch\s+principal|no\s+HEAD|em_HEAD))"
    r"|state\(u\)\s*==\s*done\s*[∧&]\s*integrado_em_HEAD\(u\))",
    re.IGNORECASE,
)
FOUNDATION_SEQUENTIAL_RE = re.compile(
    r"(?:greenfield[^.]{0,60}Partial\s+Foundation|Partial\s+Foundation[^.]{0,60}greenfield)"
    r"[^.]{0,160}Foundation[^.]{0,120}(?:estritamente\s+sequencial|sequ[êe]ncia\s+estrita)",
    re.IGNORECASE,
)
DEV_BARRIER_NO_WAIT_WAVE_RE = re.compile(
    r"(?:n[aã]o\s+aguard\w*[^.]{0,120}outras\s+(?:specs|features)[^.]{0,80}mesma\s+onda"
    r"|dev\(Fx\)\s+n[aã]o\s+aguarda\s+a\s+conclus[aã]o\s+de\s+spec\(Fy\)[^.]{0,80}mesma\s+onda)",
    re.IGNORECASE,
)
LITERAL_TOOL_REGISTRY_ERROR_RE = re.compile(
    r"unknown component:\s*tool\b.{0,40}\bnot found in registry\b",
    re.IGNORECASE,
)
FORBID_INLINE_WHEN_DEFINE_SUBAGENT_AVAILABLE_RE = re.compile(
    r"quando\s+define_subagent\s+estiver\s+dispon[íi]vel[^.]{0,120}proibido\s+degradar\s+para\s+execu[çc][aã]o\s+inline",
    re.IGNORECASE,
)
CONTROLLED_SINGLE_PROJECT_DEGRADATION_RE = re.compile(
    r"exclusivamente\s+em\s+projeto\s+[úu]nico[^.]{0,80}nunca\s+em\s+mode=solution[^.]{0,80}degrada[çc][aã]o[^.]{0,60}controlada",
    re.IGNORECASE,
)
CHECKPOINT_30_PCT_RE = re.compile(
    r"(?:≤|<=)\s*30%\s+de\s+contexto\s+livre[^.]{0,220}checkpoint\.md",
    re.IGNORECASE,
)
ROLLOVER_20_PCT_RE = re.compile(
    r"(?:rollover.{0,40}(?:≤|<=)\s*20%\s+de\s+contexto\s+livre"
    r"|(?:≤|<=)\s*20%\s+de\s+contexto\s+livre.{0,240}(?:rollover|pare.{0,60}despach))",
    re.IGNORECASE,
)
INCREMENTAL_CLOSING_RE = re.compile(
    r"fechamento\s+incremental",
    re.IGNORECASE,
)
SPEC_FAIL_TODO_NO_SPECPATH_RE = re.compile(
    r"mant[ée](?:nha|m)\s+status:\s*\"?todo\"?[^.]{0,80}n[aã]o\s+grav[ae]\s+specPath",
    re.IGNORECASE,
)
DEV_FAIL_IN_PROGRESS_NOTE_RE = re.compile(
    r"mant[ée](?:nha|m)\s+status:\s*\"?in-progress\"?[^.]{0,100}note.{0,80}nunca\s+(?:marque\s+|promove.{0,40})done",
    re.IGNORECASE,
)
PROPAGATE_BLOCKED_ONLY_DEPENDENTS_RE = re.compile(
    r"propag\w*\s+(?:state:\s*\"?)?blocked\"?\s+(?:apenas|exclusivamente)\s+(?:aos|para\s+cada)[^.]{0,100}"
    r"(?:dependentes\s+diretos\s+e\s+transitivos|Fy\s*∈\s*D\(Fx\))",
    re.IGNORECASE,
)
INDEPENDENT_BRANCHES_CONTINUE_RE = re.compile(
    r"(?:ramos\s+independentes[^.]{0,80}continuam\s+(?:executando\s+)?normalmente"
    r"|feature\s+independente[^.]{0,140}ramos\s+continuam\s+normalmente)",
    re.IGNORECASE,
)

# Regexes contratuais adicionais (TC09–TC10)
ORCHESTRATOR_ALLOWED_SINGLE_ONLY_RE = re.compile(
    r"exclusivamente\s+no\s+modo\s+single-project",
    re.IGNORECASE,
)
ORCHESTRATOR_NO_SOLUTION_OR_CONCURRENT_WRITER_RE = re.compile(
    r"nunca\s+em\s+mode=solution\s+nem\s+em\s+concorr[êe]ncia\s+com\s+spec-builder\s+ou\s+feature-builder",
    re.IGNORECASE,
)
FORBIDDEN_WORKERS_ROADMAP_WRITE_RE = re.compile(
    r"spec-worker[^.]{0,260}work-unit[^.]{0,120}nunca\s+abrem\s+docs/prd_map_progress\.json\s+para\s+escrita",
    re.IGNORECASE,
)
FORBIDDEN_ORCHESTRATOR_IN_SOLUTION_RE = re.compile(
    r"orchestrator-builder\s+em\s+mode=solution:\s*nunca\s+escreve\s+em\s+docs/prd_map_progress\.json",
    re.IGNORECASE,
)
PROGRESS_THREE_STATUS_RULE_RE = re.compile(
    r"Exactly\s+one\s+of\s+todo,\s*in-progress,\s*done\.\s*No\s+other\s+literal\s+is\s+valid\.",
    re.IGNORECASE,
)
SDD_BUILDER_ORCH_NO_SOLUTION_RE = re.compile(
    r"nunca\s+[ée]\s+acionado\s+em\s+mode=solution\s+nem\s+em\s+diret[óo]rio\s+neutro",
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


def _parse_frontmatter(content: str, path: Path) -> Dict[str, str]:
    """Faz parse minimalista (stdlib pura) do frontmatter YAML de uma skill."""
    match = FRONTMATTER_RE.match(content)
    if match is None:
        raise AssertionError(
            f"Frontmatter YAML delimitado por '---' ausente ou malformado em {_rel(path)}."
        )
    lines = match.group(1).splitlines()
    data: Dict[str, str] = {}
    idx = 0
    while idx < len(lines):
        raw_line = lines[idx]
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            idx += 1
            continue
        key_match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw_line)
        if key_match is None:
            idx += 1
            continue
        key = key_match.group(1).strip()
        value = key_match.group(2).strip()
        if value in (">", ">-", "|", "|-"):
            folded = value.startswith(">")
            block_lines: List[str] = []
            idx += 1
            while idx < len(lines):
                sub = lines[idx]
                if sub and not sub[0].isspace():
                    break
                block_lines.append(sub.strip())
                idx += 1
            joiner = " " if folded else "\n"
            data[key] = joiner.join(part for part in block_lines if part).strip()
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        data[key] = value
        idx += 1
    return data


def _strip_fenced_blocks(content: str) -> str:
    """Remove blocos de código cercados (``` ou ~~~) preservando o restante."""
    kept: List[str] = []
    fence_re = re.compile(r"^\s*(`{3,}|~{3,})")
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in content.splitlines():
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
        if not in_fence:
            kept.append(line)
    return "\n".join(kept)


def _extract_relative_markdown_links(content: str) -> List[str]:
    """Extrai destinos relativos de links Markdown fora de blocos e trechos de código."""
    without_fences = _strip_fenced_blocks(content)
    without_inline_code = INLINE_CODE_RE.sub("", without_fences)
    links: List[str] = []
    for raw_target in MARKDOWN_LINK_RE.findall(without_inline_code):
        target = raw_target.strip()
        if not target or target.startswith("#"):
            continue
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        clean_target = target.split("#", 1)[0].strip()
        if clean_target:
            links.append(clean_target)
    return links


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


def _split_frontmatter_and_body(content: str, path: Path) -> Tuple[str, str]:
    """Separa o bloco bruto do frontmatter YAML e o corpo Markdown subsequente."""
    match = FRONTMATTER_RE.match(content)
    if match is None:
        raise AssertionError(
            f"Frontmatter YAML delimitado por '---' ausente ou malformado em {_rel(path)}."
        )
    return match.group(1), content[match.end():]


def _parse_frontmatter_structure(
    frontmatter_raw: str,
) -> Tuple[Dict[str, str], Dict[str, List[str]]]:
    """Extrai chaves escalares e listas YAML simples (`key:\\n  - item`) de um frontmatter."""
    scalars: Dict[str, str] = {}
    lists: Dict[str, List[str]] = {}
    lines = frontmatter_raw.splitlines()
    idx = 0
    while idx < len(lines):
        raw_line = lines[idx]
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            idx += 1
            continue
        key_match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", raw_line)
        if key_match is None:
            idx += 1
            continue
        key = key_match.group(1).strip()
        value = key_match.group(2).strip()
        if value in (">", ">-", "|", "|-"):
            folded = value.startswith(">")
            block_lines: List[str] = []
            idx += 1
            while idx < len(lines):
                sub = lines[idx]
                if sub and not sub[0].isspace():
                    break
                block_lines.append(sub.strip())
                idx += 1
            joiner = " " if folded else "\n"
            scalars[key] = joiner.join(part for part in block_lines if part).strip()
            continue
        if value == "":
            items: List[str] = []
            idx += 1
            while idx < len(lines):
                sub = lines[idx]
                if not sub.strip():
                    idx += 1
                    continue
                if not sub[0].isspace():
                    break
                item_match = re.match(r"^\s+-\s+(.+)$", sub)
                if item_match:
                    item = item_match.group(1).strip()
                    if len(item) >= 2 and item[0] == item[-1] and item[0] in ("'", '"'):
                        item = item[1:-1]
                    items.append(item)
                idx += 1
            lists[key] = items
            scalars[key] = ""
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        scalars[key] = value
        idx += 1
    return scalars, lists


def _assert_ordered_tokens(
    testcase: unittest.TestCase,
    text: str,
    tokens: Sequence[str],
    context: str,
) -> None:
    """Garante que todos os tokens aparecem em ordem estritamente crescente em `text`."""
    cursor = -1
    for token in tokens:
        pos = text.find(token, cursor + 1)
        testcase.assertNotEqual(
            pos,
            -1,
            f"Token {token!r} ausente ou fora de ordem em {context}.",
        )
        cursor = pos


class TestOrchestratorContracts(unittest.TestCase):
    """Valida contratos estruturais e operacionais da skill orchestrator-builder (TC01–TC12)."""

    def test_orchestrator_skill_frontmatter_and_structure(self) -> None:
        """TC01 (AC1): frontmatter YAML, links válidos, referência dag-scheduler e exatamente 13 agentes."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        # 1. Frontmatter YAML de skills/orchestrator-builder/SKILL.md
        frontmatter = _parse_frontmatter(skill_text, ORCHESTRATOR_SKILL_PATH)
        with self.subTest(check="frontmatter"):
            self.assertEqual(
                frontmatter.get("name"),
                "orchestrator-builder",
                "Campo 'name' do frontmatter deve ser exatamente 'orchestrator-builder'.",
            )
            description = frontmatter.get("description", "").strip()
            self.assertTrue(
                description,
                "Campo 'description' do frontmatter de orchestrator-builder/SKILL.md não pode ser vazio.",
            )
            self.assertRegex(
                description,
                SINGLE_PROJECT_SCOPE_RE,
                "Descrição do frontmatter deve delimitar explicitamente escopo single-project em pt-BR.",
            )
            self.assertIn(
                "solution-builder",
                description,
                "Descrição do frontmatter deve referenciar precedência do solution-builder.",
            )
            self.assertRegex(
                description,
                FORBID_MODE_SOLUTION_IN_DESC_RE,
                "Descrição do frontmatter deve proibir uso em mode=solution.",
            )

        # 2. Existência de references/dag-scheduler.md e link relativo em SKILL.md
        skill_links = _extract_relative_markdown_links(skill_text)
        dag_links = _extract_relative_markdown_links(dag_text)
        with self.subTest(check="dag_scheduler_reference"):
            self.assertTrue(
                DAG_SCHEDULER_PATH.is_file(),
                f"Referência esperada não encontrada: {_rel(DAG_SCHEDULER_PATH)}.",
            )
            self.assertIn(
                "references/dag-scheduler.md",
                skill_links,
                "SKILL.md deve conter link relativo explícito para references/dag-scheduler.md.",
            )

        # 3. Todos os links relativos Markdown em SKILL.md e dag-scheduler.md apontam para arquivos reais
        for doc_path, links in (
            (ORCHESTRATOR_SKILL_PATH, skill_links),
            (DAG_SCHEDULER_PATH, dag_links),
        ):
            with self.subTest(check="relative_links", doc=_rel(doc_path)):
                self.assertTrue(
                    links,
                    f"Nenhum link relativo Markdown encontrado em {_rel(doc_path)}.",
                )
                for target in links:
                    resolved = (doc_path.parent / target).resolve()
                    self.assertTrue(
                        resolved.is_file(),
                        f"Link relativo quebrado em {_rel(doc_path)}: {target!r} -> {resolved}.",
                    )

        # 4. Exatamente 13 agentes sincronizados nas 3 árvores (sem 14º agente)
        for tree_dir, pattern in AGENT_TREE_GLOBS:
            with self.subTest(check="agent_count", tree=tree_dir):
                tree_path = PLUGIN_ROOT / tree_dir
                self.assertTrue(
                    tree_path.is_dir(),
                    f"Diretório de agentes ausente: {tree_dir}.",
                )
                matched_files = sorted(tree_path.glob(pattern))
                self.assertEqual(
                    len(matched_files),
                    EXPECTED_AGENT_COUNT,
                    f"Esperados exatamente {EXPECTED_AGENT_COUNT} agentes em {tree_dir}/{pattern}; "
                    f"encontrados {len(matched_files)}: {[p.name for p in matched_files]}.",
                )
                self.assertFalse(
                    any("orchestrator" in p.name for p in matched_files),
                    f"Nenhum 14º agente orchestrator deve ser criado em {tree_dir}/.",
                )

    def test_solution_builder_precedence_step_zero(self) -> None:
        """TC02 (AC2): Passo 0 antes de leituras/escritas, sonda de solução e precedência absoluta."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)

        # Passo 0 deve aparecer antes do Passo 1
        step_0_pos = skill_text.find("## Passo 0:")
        step_1_pos = skill_text.find("## Passo 1:")
        self.assertNotEqual(step_0_pos, -1, "Seção '## Passo 0:' ausente em orchestrator-builder/SKILL.md.")
        self.assertNotEqual(step_1_pos, -1, "Seção '## Passo 1:' ausente em orchestrator-builder/SKILL.md.")
        self.assertLess(
            step_0_pos,
            step_1_pos,
            "Passo 0 deve preceder o Passo 1 (leitura de PRD, roadmap e pré-voo).",
        )

        step_0 = _extract_markdown_section(skill_text, r"Passo\s+0:", level=2)
        step_0_plain = _plain_normalized(step_0)

        with self.subTest(check="step_zero_before_reads_and_writes"):
            self.assertRegex(
                step_0_plain,
                STEP_ZERO_BEFORE_READ_RE,
                "Passo 0 deve exigir execução antes de ler docs/PRD.md ou realizar qualquer mutação em disco.",
            )

        with self.subTest(check="solution_probe_paths"):
            self.assertIn(
                "docs/solutions/*/solution.json",
                step_0,
                "Passo 0 deve sondar docs/solutions/*/solution.json no projeto atual.",
            )
            self.assertIn(
                "./*/docs/solutions/*/solution.json",
                step_0,
                "Passo 0 deve sondar ./ */docs/solutions/*/solution.json nos filhos imediatos.",
            )
            self.assertIn(
                "filhos imediatos",
                step_0_plain,
                "Passo 0 deve verificar explicitamente projetos filhos imediatos.",
            )

        with self.subTest(check="refusal_and_redirection"):
            self.assertRegex(
                step_0_plain,
                NEUTRAL_DIR_REFUSE_RE,
                "Passo 0 deve recusar execução em diretório neutro e redirecionar para sdd-solution-builder.",
            )
            self.assertRegex(
                step_0_plain,
                MODE_SOLUTION_REFUSE_RE,
                "Passo 0 deve recusar invocação com mode=solution ou pedido multiprojeto.",
            )
            self.assertRegex(
                step_0_plain,
                FORBID_SUB_ORCHESTRATOR_SOLUTION_RE,
                "Passo 0 deve proibir explicitamente atuar como sub-orquestrador dentro de mode=solution.",
            )
            self.assertRegex(
                step_0_plain,
                FORBID_TWO_COORDINATORS_RE,
                "Passo 0 deve proibir explicitamente manter dois coordenadores globais concorrentes.",
            )
            self.assertIn(
                "Nenhuma escrita",
                step_0_plain,
                "Recusas do Passo 0 devem garantir zero escritas em disco.",
            )

    def test_participant_project_local_scope_blocks_pending_external_links(self) -> None:
        """TC03 (AC2): projeto participante redireciona por padrão e bloqueia providers externos em scope=local-only."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        # 1. SKILL.md — Passo 0 (Cenários 3 e 4)
        step_0 = _extract_markdown_section(skill_text, r"Passo\s+0:", level=2)
        step_0_plain = _plain_normalized(step_0)

        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="default_redirect_without_local_scope"):
            self.assertRegex(
                step_0_plain,
                PARTICIPANT_DEFAULT_REDIRECT_RE,
                "Projeto participante sem escopo local explícito deve redirecionar por padrão para sdd-solution-builder.",
            )
            self.assertIn(
                "scope=local-only",
                step_0,
                "Passo 0 deve documentar a opção explícita scope=local-only.",
            )

        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="local_only_contract"):
            self.assertRegex(
                step_0_plain,
                LOCAL_ONLY_READ_ONLY_RE,
                "Sob scope=local-only, SKILL.md deve exigir leitura de solution.json em modo somente leitura.",
            )
            self.assertIn(
                "links",
                step_0,
                "Sob scope=local-only, SKILL.md deve listar links potencialmente afetados.",
            )
            self.assertRegex(
                step_0_plain,
                LOCAL_ONLY_BLOCK_EXTERNAL_PROVIDER_RE,
                "Sob scope=local-only, SKILL.md deve marcar como blocked consumidoras com provider externo pendente (projectId:Fxx).",
            )
            self.assertRegex(
                step_0_plain,
                LOCAL_ONLY_FORBID_EDIT_SOLUTIONS_RE,
                "SKILL.md deve proibir editar arquivos em docs/solutions/.",
            )

        # 2. dag-scheduler.md — Seção 5.4 (Links Externos em scope=local-only)
        section_5_4 = _extract_markdown_section(
            dag_text,
            r"5\.4\s+Links\s+Externos\s+em\s+Projeto\s+Participante",
            level=3,
        )
        section_5_4_plain = _plain_normalized(section_5_4)

        with self.subTest(doc=_rel(DAG_SCHEDULER_PATH), check="section_5_4_local_only"):
            self.assertIn("scope=local-only", section_5_4)
            self.assertIn("docs/solutions/<id>/solution.json", section_5_4)
            self.assertIn("projectId:Fxx", section_5_4)
            self.assertRegex(
                section_5_4_plain,
                LOCAL_ONLY_READ_ONLY_RE,
                "Seção 5.4 de dag-scheduler.md deve exigir leitura de solution.json em modo somente leitura.",
            )
            self.assertRegex(
                section_5_4_plain,
                LOCAL_ONLY_FORBID_EDIT_SOLUTIONS_RE,
                "Seção 5.4 de dag-scheduler.md deve proibir edição em docs/solutions/.",
            )
            self.assertRegex(
                section_5_4_plain,
                LOCAL_ONLY_BLOCK_EXTERNAL_PROVIDER_RE,
                "Seção 5.4 de dag-scheduler.md deve marcar consumidora com provider externo pendente (projectId:Fxx) como blocked.",
            )
            self.assertIn(
                "blocked_reason",
                section_5_4,
                "Seção 5.4 de dag-scheduler.md deve exigir blocked_reason rastreável.",
            )

    def test_flat_dag_scheduler_single_slot_pool_and_priority(self) -> None:
        """TC04 (AC3): flat scheduler sem sub-orquestradores, pool único, reciclagem e prioridade WIP."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        for path, text in (
            (ORCHESTRATOR_SKILL_PATH, skill_text),
            (DAG_SCHEDULER_PATH, dag_text),
        ):
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path), check="flat_scheduler_and_pool"):
                self.assertRegex(
                    plain,
                    FLAT_SCHEDULER_RE,
                    f"Modelo flat scheduler / agendador DAG plano ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    FORBID_NESTED_SUBORCHESTRATORS_RE,
                    f"Proibição de despachar sdd-spec-builder ou sdd-feature-builder como sub-orquestradores ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CONCURRENCY_CAP_RE,
                    f"Pool único min(max-workers, workerSlotCap) ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "cleanContextParam",
                    text,
                    f"Uso obrigatório de cleanContextParam ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    SLOT_RECYCLING_RE,
                    f"Reciclagem de slot por unidade ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    FORBID_WORKER_REUSE_RE,
                    f"Proibição de reutilização de worker entre features/papéis ausente em {_rel(path)}.",
                )

        # Ordem estrita de prioridade WIP e desempate em SKILL.md (Seção 2.2)
        skill_2_2 = _extract_markdown_section(
            skill_text,
            r"2\.2\s+M[áa]quina\s+de\s+Estados\s+e\s+Prioridade\s+WIP",
            level=3,
        )
        skill_2_2_plain = _plain_normalized(skill_2_2)
        with self.subTest(doc=_rel(ORCHESTRATOR_SKILL_PATH), check="wip_priority_and_tiebreak"):
            self.assertRegex(
                skill_2_2_plain,
                WIP_PRIORITY_INLINE_RE,
                "Ordem estrita 'verifying > integrating > dev_running > spec_ready > spec_running' ausente em SKILL.md.",
            )
            _assert_ordered_tokens(
                self,
                skill_2_2_plain.lower(),
                ("menor onda", "maior prioridade", "menor id"),
                f"{_rel(ORCHESTRATOR_SKILL_PATH)} (Seção 2.2 — desempate)",
            )

        # Ordem estrita de prioridade WIP e desempate em dag-scheduler.md (Seção 4)
        dag_section_4 = _extract_markdown_section(
            dag_text,
            r"4\.\s+Ordem\s+Estrita\s+de\s+Prioriza[çc][aã]o\s+WIP",
            level=2,
        )
        dag_4_1 = _extract_markdown_section(
            dag_text,
            r"4\.1\s+Crit[ée]rio\s+de\s+Desempate",
            level=3,
        )
        with self.subTest(doc=_rel(DAG_SCHEDULER_PATH), check="wip_priority_table_and_tiebreak"):
            _assert_ordered_tokens(
                self,
                dag_section_4,
                WIP_PRIORITY_ORDER,
                f"{_rel(DAG_SCHEDULER_PATH)} (Seção 4 — tabela WIP)",
            )
            _assert_ordered_tokens(
                self,
                _plain_normalized(dag_4_1).lower(),
                ("menor onda", "maior prioridade", "menor id"),
                f"{_rel(DAG_SCHEDULER_PATH)} (Seção 4.1 — desempate)",
            )

    def test_dag_barriers_preserve_pattern_discovery_and_unlock_dev(self) -> None:
        """TC05 (AC4): Barreira de Spec preserva Pattern Discovery/Foundation e Barreira de Dev libera pós-spec."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        for path, text in (
            (ORCHESTRATOR_SKILL_PATH, skill_text),
            (DAG_SCHEDULER_PATH, dag_text),
        ):
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path), check="spec_barrier"):
                self.assertIn(
                    "Pattern Discovery",
                    text,
                    f"Preservação de Pattern Discovery ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    SPEC_BARRIER_DEPS_DONE_RE,
                    f"Barreira de Spec exigindo dependências done e integradas no HEAD ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    FOUNDATION_SEQUENTIAL_RE,
                    f"Regra de Foundation sequencial em greenfield/Partial Foundation ausente em {_rel(path)}.",
                )

            with self.subTest(doc=_rel(path), check="dev_barrier"):
                for token in (
                    "Step 5",
                    "specPath",
                    "base_commit",
                    "git worktree add",
                    "worktrees=auto",
                    "worktrees=off",
                ):
                    self.assertIn(
                        token,
                        text,
                        f"Marcador da Barreira de Dev {token!r} ausente em {_rel(path)}.",
                    )
                self.assertRegex(
                    plain,
                    DEV_BARRIER_NO_WAIT_WAVE_RE,
                    f"Liberação imediata de dev(Fx) sem aguardar outras specs da mesma onda ausente em {_rel(path)}.",
                )

    def test_define_subagent_fallback_and_no_inline_degradation(self) -> None:
        """TC06 (AC5) + F10 TC14 (AC3/AC4/AC7): 8 capacidades, workers sem colisão, readOnlyShellCapability e sem inline."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)

        section_1_3 = _extract_markdown_section(
            skill_text,
            r"1\.3\s+Capacidades\s+do\s+Harness",
            level=3,
        )
        section_1_3_plain = _plain_normalized(section_1_3)
        with self.subTest(check="capabilities_in_section_1_3"):
            self.assertRegex(
                section_1_3_plain,
                r"8\s+capacidades\s+operacionais",
                "Seção 1.3 de SKILL.md deve declarar explicitamente as 8 capacidades operacionais.",
            )
            self.assertIn("harnessToolProfile", section_1_3)
            self.assertIn("readOnlyShellCapability", section_1_3)
            for value in READ_ONLY_SHELL_CAPABILITY_VALUES:
                self.assertIn(
                    value,
                    section_1_3,
                    f"Valor {value!r} de readOnlyShellCapability ausente na Seção 1.3 de SKILL.md.",
                )
            self.assertIn("subagentToolRegistry", section_1_3)
            for value in SUBAGENT_TOOL_REGISTRY_VALUES:
                self.assertIn(
                    value,
                    section_1_3,
                    f"Valor {value!r} de subagentToolRegistry ausente na Seção 1.3 de SKILL.md.",
                )
            self.assertIn("dynamicSubagentFallback", section_1_3)
            for value in DYNAMIC_SUBAGENT_FALLBACK_VALUES:
                self.assertIn(
                    value,
                    section_1_3,
                    f"Valor {value!r} de dynamicSubagentFallback ausente na Seção 1.3 de SKILL.md.",
                )

        section_1_5 = _extract_markdown_section(
            skill_text,
            r"1\.5\s+Protocolo\s+Oficial\s+de\s+Fallback\s+via\s+`?define_subagent`?",
            level=3,
        )
        section_1_5_plain = _plain_normalized(section_1_5)

        with self.subTest(check="fallback_trigger_and_primitive"):
            self.assertRegex(
                section_1_5_plain,
                LITERAL_TOOL_REGISTRY_ERROR_RE,
                "Gatilho literal 'unknown component: tool ... not found in registry' ausente na Seção 1.5.",
            )
            for token in (
                "define_subagent",
                "EnableWriteTools",
                "model: inherit",
                "cleanContextParam",
                "silent-tool-starvation",
                "readOnlyShellCapability",
                "tool-registry-fallback",
                "readonly-shell-elevation",
                "unit_id",
                "actionability",
                "Desvios de Orquestração",
                "reason",
                "requeue_opportunity",
                EXECUTABLE_REQUEUE_COMMAND,
            ):
                self.assertIn(
                    token,
                    section_1_5,
                    f"Token obrigatório do fallback {token!r} ausente na Seção 1.5 de SKILL.md.",
                )

        # Mapeamento exato de workers canônicos sem colisão de nomes e EnableWriteTools por papel
        role_patterns: Tuple[Tuple[str, str], ...] = (
            (
                "spec-builder-worker",
                r"spec-builder-worker\s*[→>-]+\s*EnableWriteTools:\s*true[^.\n]{0,80}spec-worker",
            ),
            (
                "<stack>-specialist-worker",
                r"<stack>-specialist-worker\s*[→>-]+\s*EnableWriteTools:\s*true[^.\n]{0,80}implementation",
            ),
            (
                "test-author-worker",
                r"test-author-worker\s*[→>-]+\s*EnableWriteTools:\s*true[^.\n]{0,80}test-authoring",
            ),
            (
                "prd-reviewer-worker",
                r"prd-reviewer-worker\s*[→>-]+\s*EnableWriteTools:\s*false\s+e\s+write_files:\s*\[\]",
            ),
            (
                "diagnostic-readonly-worker",
                r"diagnostic-readonly-worker\s*[→>-]+\s*EnableWriteTools:\s*false\s+e\s+write_files:\s*\[\][^.\n]{0,80}diagnostic",
            ),
            (
                "test-runner-worker",
                r"test-runner-worker\s*[→>-]+\s*[^.\n]{0,60}test-execution[^.\n]{0,40}write_files:\s*\[\]",
            ),
            (
                "diagnostic-shell-worker",
                r"diagnostic-shell-worker\s*[→>-]+\s*[^\n]{0,120}diagnostic[^\n]{0,120}write_files:\s*\[\]",
            ),
        )
        for role_label, pattern in role_patterns:
            with self.subTest(check="enable_write_tools_mapping", role=role_label):
                self.assertRegex(
                    section_1_5_plain,
                    pattern,
                    f"Mapeamento de EnableWriteTools incorreto ou ausente para {role_label} na Seção 1.5.",
                )

        with self.subTest(check="zero_collided_legacy_worker_names"):
            for legacy_name in ("test-specialist-worker", "diagnostic-worker"):
                self.assertNotIn(
                    legacy_name,
                    section_1_5,
                    f"Nome colidido legado {legacy_name!r} não deve permanecer na Seção 1.5 de SKILL.md.",
                )

        with self.subTest(check="readonly_shell_capability_and_audit_rules"):
            self.assertRegex(
                section_1_5_plain,
                r"Regra\s+de\s+EnableWriteTools\s+para\s+test-runner-worker\s+e\s+diagnostic-shell-worker",
                "Regra explícita de EnableWriteTools para test-runner-worker e diagnostic-shell-worker ausente na Seção 1.5.",
            )
            self.assertRegex(
                section_1_5_plain,
                r"readOnlyShellCapability\s*=\s*desacoplado:\s*EnableWriteTools:\s*false",
                "Regra EnableWriteTools: false para readOnlyShellCapability=desacoplado ausente na Seção 1.5.",
            )
            self.assertRegex(
                section_1_5_plain,
                r"readOnlyShellCapability\s*=\s*acoplado-a-write-tools:\s*EnableWriteTools:\s*true[^.\n]{0,80}write_files:\s*\[\]",
                "Regra EnableWriteTools: true sob write_files: [] para readOnlyShellCapability=acoplado-a-write-tools ausente na Seção 1.5.",
            )
            self.assertIn(
                "git status --porcelain=v1",
                section_1_5,
                "Auditoria pré/pós-unidade via 'git status --porcelain=v1' ausente na Seção 1.5.",
            )
            for actionability in DEVIATION_ACTIONABILITY_VALUES:
                self.assertIn(
                    actionability,
                    section_1_5,
                    f"Valor de actionability {actionability!r} ausente na Seção 1.5 de SKILL.md.",
                )

        with self.subTest(check="no_inline_and_controlled_degradation"):
            self.assertRegex(
                section_1_5_plain,
                FORBID_INLINE_WHEN_DEFINE_SUBAGENT_AVAILABLE_RE,
                "Proibição de degradar para execução inline quando define_subagent está disponível ausente na Seção 1.5.",
            )
            self.assertRegex(
                section_1_5_plain,
                CONTROLLED_SINGLE_PROJECT_DEGRADATION_RE,
                "Degradação controlada restrita a projeto único (nunca mode=solution) quando indisponível ausente na Seção 1.5.",
            )

    def test_unified_state_machine_layer1_ledger_and_rollover(self) -> None:
        """TC07 (AC6): 8 estados, campos aditivos, JSON válido de ledger.json, ≤30% checkpoint e ≤20% rollover."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        # 1. Presença dos 8 estados, campos aditivos, Camada 1, gatilhos ≤30% / ≤20% e fechamento incremental
        for path, text in (
            (ORCHESTRATOR_SKILL_PATH, skill_text),
            (DAG_SCHEDULER_PATH, dag_text),
        ):
            plain = _plain_normalized(text)
            with self.subTest(doc=_rel(path), check="eight_states_and_additive_fields"):
                for state in DAG_STATES:
                    self.assertIn(
                        state,
                        text,
                        f"Estado formal {state!r} ausente em {_rel(path)}.",
                    )
                for field in ("pipeline_mode", "feature_states", "stage"):
                    self.assertIn(
                        field,
                        text,
                        f"Campo aditivo {field!r} ausente em {_rel(path)}.",
                    )
                self.assertIn(
                    LAYER1_RUN_PATH,
                    text,
                    f"Caminho canônico da Camada 1 ({LAYER1_RUN_PATH}) ausente em {_rel(path)}.",
                )
                self.assertIn(
                    "checkpoint.md",
                    text,
                    f"Referência a checkpoint.md ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    CHECKPOINT_30_PCT_RE,
                    f"Gatilho de checkpoint ≤ 30% de contexto livre ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    ROLLOVER_20_PCT_RE,
                    f"Gatilho de rollover ≤ 20% de contexto livre ausente em {_rel(path)}.",
                )
                self.assertRegex(
                    plain,
                    INCREMENTAL_CLOSING_RE,
                    f"Regra de fechamento incremental por feature ausente em {_rel(path)}.",
                )

        # 2. Parse estrito via json.loads do exemplo de ledger.json em dag-scheduler.md (Seção 6.1)
        section_6_1 = _extract_markdown_section(
            dag_text,
            r"6\.1\s+Campos\s+Aditivos\s+Retrocompat[íi]veis\s+de\s+`?ledger\.json`?",
            level=3,
        )
        json_blocks = _extract_fenced_blocks(section_6_1, lang="json")
        with self.subTest(doc=_rel(DAG_SCHEDULER_PATH), check="ledger_json_example"):
            self.assertTrue(
                json_blocks,
                "Bloco de exemplo ```json de ledger.json ausente na Seção 6.1 de dag-scheduler.md.",
            )
            ledger_data: Dict[str, object] = json.loads(json_blocks[0])
            self.assertEqual(
                ledger_data.get("pipeline_mode"),
                "continuous-spec-dev",
                "pipeline_mode no exemplo de ledger.json deve ser 'continuous-spec-dev'.",
            )

            feature_states = ledger_data.get("feature_states")
            self.assertIsInstance(feature_states, dict)
            assert isinstance(feature_states, dict)
            self.assertTrue(
                feature_states,
                "feature_states no exemplo de ledger.json não pode ser vazio.",
            )
            for feature_id, entry in feature_states.items():
                self.assertIsInstance(entry, dict, f"Entrada feature_states[{feature_id!r}] deve ser objeto.")
                assert isinstance(entry, dict)
                self.assertIn(
                    entry.get("state"),
                    DAG_STATES,
                    f"Estado inválido em feature_states[{feature_id!r}]: {entry.get('state')!r}.",
                )
                for req_key in ("depends_on", "spec_commit", "worktree", "blocked_reason"):
                    self.assertIn(
                        req_key,
                        entry,
                        f"Chave {req_key!r} ausente em feature_states[{feature_id!r}].",
                    )

            units = ledger_data.get("units")
            self.assertIsInstance(units, list)
            assert isinstance(units, list)
            self.assertTrue(units, "units[] no exemplo de ledger.json não pode ser vazio.")
            observed_stages = set()
            for unit in units:
                self.assertIsInstance(unit, dict)
                assert isinstance(unit, dict)
                stage = unit.get("stage")
                self.assertIn(
                    stage,
                    ("spec", "dev"),
                    f"units[].stage inválido no exemplo de ledger.json: {stage!r}.",
                )
                observed_stages.add(stage)
            self.assertEqual(
                observed_stages,
                {"spec", "dev"},
                "Exemplo de ledger.json deve demonstrar unidades com stage 'spec' e 'dev'.",
            )

            capabilities = ledger_data.get("capabilities")
            self.assertIsInstance(capabilities, dict)
            assert isinstance(capabilities, dict)
            self.assertIn("harnessToolProfile", capabilities)
            self.assertTrue(
                isinstance(capabilities["harnessToolProfile"], str)
                and bool(capabilities["harnessToolProfile"].strip()),
                "capabilities.harnessToolProfile no exemplo de ledger.json deve ser string não vazia.",
            )
            self.assertIn("readOnlyShellCapability", capabilities)
            self.assertIn(
                capabilities["readOnlyShellCapability"],
                READ_ONLY_SHELL_CAPABILITY_VALUES,
            )
            self.assertIn("subagentToolRegistry", capabilities)
            self.assertIn(
                capabilities["subagentToolRegistry"],
                SUBAGENT_TOOL_REGISTRY_VALUES,
            )
            self.assertIn("dynamicSubagentFallback", capabilities)
            self.assertIn(
                capabilities["dynamicSubagentFallback"],
                DYNAMIC_SUBAGENT_FALLBACK_VALUES,
            )

            deviations = ledger_data.get("orchestration_deviations")
            self.assertIsInstance(deviations, list)
            assert isinstance(deviations, list)
            self.assertTrue(
                deviations,
                "orchestration_deviations[] no exemplo de ledger.json não pode ser vazio.",
            )
            deviation_types: Set[str] = set()
            for deviation in deviations:
                self.assertIsInstance(deviation, dict)
                assert isinstance(deviation, dict)
                dev_type = deviation.get("type")
                self.assertIsInstance(dev_type, str)
                assert isinstance(dev_type, str)
                deviation_types.add(dev_type)
                self.assertTrue(
                    isinstance(deviation.get("unit_id"), str) and bool(deviation["unit_id"].strip()),
                    f"Desvio {dev_type!r} em dag-scheduler.md deve declarar unit_id não vazio.",
                )
                self.assertIn(
                    deviation.get("actionability"),
                    DEVIATION_ACTIONABILITY_VALUES,
                    f"Desvio {dev_type!r} em dag-scheduler.md deve declarar actionability válido.",
                )
            self.assertTrue(
                {"tool-registry-fallback", "readonly-shell-elevation"}.issubset(deviation_types),
                "Exemplo de ledger.json em dag-scheduler.md deve separar tool-registry-fallback e readonly-shell-elevation.",
            )

        # 3. Template estendido de checkpoint.md na Seção 6.2
        section_6_2 = _extract_markdown_section(
            dag_text,
            r"6\.2\s+Template\s+Estendido\s+de\s+`?checkpoint\.md`?",
            level=3,
        )
        checkpoint_blocks = _extract_fenced_blocks(section_6_2, lang="markdown")
        with self.subTest(doc=_rel(DAG_SCHEDULER_PATH), check="checkpoint_template"):
            self.assertTrue(
                checkpoint_blocks,
                "Template ```markdown de checkpoint.md ausente na Seção 6.2 de dag-scheduler.md.",
            )
            checkpoint_template = checkpoint_blocks[0]
            for marker in (
                "continuous-spec-dev",
                "Estado DAG",
                "Spec Commit",
                "Stage",
                "harnessToolProfile",
                "readOnlyShellCapability",
                "subagentToolRegistry",
                "dynamicSubagentFallback",
                "readonly-shell-elevation",
                "unit_id",
                "actionability",
            ):
                self.assertIn(
                    marker,
                    checkpoint_template,
                    f"Marcador {marker!r} ausente no template de checkpoint.md (Seção 6.2).",
                )

        # 4. Extensão aditiva em skills/feature-builder/references/wave-execution.md
        wave_text = _read_text(WAVE_EXECUTION_PATH)
        wave_json_blocks = _extract_fenced_blocks(wave_text, lang="json")
        with self.subTest(doc=_rel(WAVE_EXECUTION_PATH), check="wave_execution_json_blocks"):
            self.assertTrue(
                wave_json_blocks,
                f"Nenhum bloco ```json encontrado em {_rel(WAVE_EXECUTION_PATH)}.",
            )
            parsed_ledgers: List[Dict[str, object]] = []
            for idx, raw_block in enumerate(wave_json_blocks):
                try:
                    parsed = json.loads(raw_block)
                except json.JSONDecodeError as exc:
                    self.fail(
                        f"Bloco ```json #{idx + 1} inválido em {_rel(WAVE_EXECUTION_PATH)}: {exc}"
                    )
                self.assertIsInstance(
                    parsed,
                    dict,
                    f"Bloco ```json #{idx + 1} em {_rel(WAVE_EXECUTION_PATH)} deve ser um objeto JSON.",
                )
                assert isinstance(parsed, dict)
                parsed_ledgers.append(parsed)

            continuous_ledgers = [
                block
                for block in parsed_ledgers
                if block.get("pipeline_mode") == "continuous-spec-dev"
            ]
            self.assertTrue(
                continuous_ledgers,
                f"Nenhum bloco ```json com pipeline_mode == 'continuous-spec-dev' encontrado em {_rel(WAVE_EXECUTION_PATH)}.",
            )
            wave_continuous = continuous_ledgers[0]

            wave_feature_states = wave_continuous.get("feature_states")
            self.assertIsInstance(wave_feature_states, dict)
            assert isinstance(wave_feature_states, dict)
            self.assertTrue(
                wave_feature_states,
                f"feature_states no bloco continuous-spec-dev de {_rel(WAVE_EXECUTION_PATH)} não pode ser vazio.",
            )
            for feature_id, entry in wave_feature_states.items():
                self.assertIsInstance(
                    entry,
                    dict,
                    f"Entrada feature_states[{feature_id!r}] em {_rel(WAVE_EXECUTION_PATH)} deve ser objeto.",
                )
                assert isinstance(entry, dict)
                self.assertIn(
                    entry.get("state"),
                    DAG_STATES,
                    f"Estado inválido em feature_states[{feature_id!r}] de {_rel(WAVE_EXECUTION_PATH)}: {entry.get('state')!r}.",
                )
                for req_key in ("depends_on", "spec_commit", "worktree", "blocked_reason"):
                    self.assertIn(
                        req_key,
                        entry,
                        f"Chave {req_key!r} ausente em feature_states[{feature_id!r}] de {_rel(WAVE_EXECUTION_PATH)}.",
                    )

            wave_units = wave_continuous.get("units")
            self.assertIsInstance(wave_units, list)
            assert isinstance(wave_units, list)
            self.assertTrue(
                wave_units,
                f"units[] no bloco continuous-spec-dev de {_rel(WAVE_EXECUTION_PATH)} não pode ser vazio.",
            )
            wave_stages = set()
            for unit in wave_units:
                self.assertIsInstance(unit, dict)
                assert isinstance(unit, dict)
                stage = unit.get("stage")
                self.assertIn(
                    stage,
                    ("spec", "dev"),
                    f"units[].stage inválido em {_rel(WAVE_EXECUTION_PATH)}: {stage!r}.",
                )
                wave_stages.add(stage)
            self.assertEqual(
                wave_stages,
                {"spec", "dev"},
                f"Bloco continuous-spec-dev em {_rel(WAVE_EXECUTION_PATH)} deve demonstrar units[].stage 'spec' e 'dev'.",
            )

            wave_caps = wave_continuous.get("capabilities")
            self.assertIsInstance(wave_caps, dict)
            assert isinstance(wave_caps, dict)
            self.assertIn("harnessToolProfile", wave_caps)
            self.assertTrue(
                isinstance(wave_caps["harnessToolProfile"], str)
                and bool(wave_caps["harnessToolProfile"].strip()),
                f"capabilities.harnessToolProfile no bloco continuous-spec-dev de {_rel(WAVE_EXECUTION_PATH)} deve ser string não vazia.",
            )
            self.assertIn("readOnlyShellCapability", wave_caps)
            self.assertIn(
                wave_caps["readOnlyShellCapability"],
                READ_ONLY_SHELL_CAPABILITY_VALUES,
            )
            self.assertIn("subagentToolRegistry", wave_caps)
            self.assertIn(
                wave_caps["subagentToolRegistry"],
                SUBAGENT_TOOL_REGISTRY_VALUES,
            )
            self.assertIn("dynamicSubagentFallback", wave_caps)
            self.assertIn(
                wave_caps["dynamicSubagentFallback"],
                DYNAMIC_SUBAGENT_FALLBACK_VALUES,
            )

            wave_deviations = wave_continuous.get("orchestration_deviations")
            self.assertIsInstance(wave_deviations, list)
            assert isinstance(wave_deviations, list)
            wave_dev_types: Set[str] = set()
            for deviation in wave_deviations:
                self.assertIsInstance(deviation, dict)
                assert isinstance(deviation, dict)
                dev_type = deviation.get("type")
                self.assertIsInstance(dev_type, str)
                assert isinstance(dev_type, str)
                wave_dev_types.add(dev_type)
                self.assertTrue(
                    isinstance(deviation.get("unit_id"), str) and bool(deviation["unit_id"].strip()),
                    f"Desvio {dev_type!r} em {_rel(WAVE_EXECUTION_PATH)} deve declarar unit_id não vazio.",
                )
                self.assertIn(
                    deviation.get("actionability"),
                    DEVIATION_ACTIONABILITY_VALUES,
                    f"Desvio {dev_type!r} em {_rel(WAVE_EXECUTION_PATH)} deve declarar actionability válido.",
                )
            self.assertTrue(
                {"tool-registry-fallback", "readonly-shell-elevation"}.issubset(wave_dev_types),
                f"Bloco continuous-spec-dev em {_rel(WAVE_EXECUTION_PATH)} deve separar tool-registry-fallback e readonly-shell-elevation.",
            )

        wave_section_2_2 = _extract_markdown_section(
            wave_text,
            r"2\.2\s+Gatilho\s+de\s+Checkpoint",
            level=3,
        )
        with self.subTest(doc=_rel(WAVE_EXECUTION_PATH), check="wave_execution_checkpoint_and_states"):
            for marker in ("checkpoint.md", "Estado DAG", "Spec Commit", "continuous-spec-dev"):
                self.assertIn(
                    marker,
                    wave_section_2_2,
                    f"Marcador {marker!r} ausente na Seção 2.2 de {_rel(WAVE_EXECUTION_PATH)}.",
                )
            for state in DAG_STATES:
                self.assertIn(
                    state,
                    wave_section_2_2,
                    f"Estado formal {state!r} ausente na documentação de checkpoint.md em {_rel(WAVE_EXECUTION_PATH)}.",
                )
                self.assertIn(
                    state,
                    wave_text,
                    f"Estado formal {state!r} ausente em {_rel(WAVE_EXECUTION_PATH)}.",
                )

    def test_failure_isolation_and_branch_blocking_in_dag(self) -> None:
        """TC08 (AC7): isolamento de falhas em spec(Fx)/dev(Fx) e propagação restrita ao subgrafo dependente."""
        skill_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)

        skill_3_2 = _extract_markdown_section(
            skill_text,
            r"3\.2\s+Isolamento\s+de\s+Falhas",
            level=3,
        )
        dag_section_5 = _extract_markdown_section(
            dag_text,
            r"5\.\s+Isolamento\s+de\s+Falhas",
            level=2,
        )

        for label, section_text in (
            (f"{_rel(ORCHESTRATOR_SKILL_PATH)}#3.2", skill_3_2),
            (f"{_rel(DAG_SCHEDULER_PATH)}#5", dag_section_5),
        ):
            plain = _plain_normalized(section_text)
            with self.subTest(doc=label, check="spec_failure_keeps_todo"):
                self.assertRegex(
                    plain,
                    SPEC_FAIL_TODO_NO_SPECPATH_RE,
                    f"Falha em spec(Fx) deve manter status: todo sem gravar specPath em {label}.",
                )
            with self.subTest(doc=label, check="dev_hard_fail_keeps_in_progress"):
                self.assertRegex(
                    plain,
                    DEV_FAIL_IN_PROGRESS_NOTE_RE,
                    f"Hard-fail em dev(Fx) deve manter status: in-progress com motivo em note (nunca done) em {label}.",
                )
                self.assertIn(
                    "retries",
                    plain.lower(),
                    f"Referência ao limite de retries em hard-fail ausente em {label}.",
                )
            with self.subTest(doc=label, check="selective_propagation_and_continuity"):
                self.assertIn(
                    "dependentes diretos e transitivos",
                    plain.lower(),
                    f"Referência explícita a dependentes diretos e transitivos ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    PROPAGATE_BLOCKED_ONLY_DEPENDENTS_RE,
                    f"Propagação de blocked restrita a dependentes diretos e transitivos ausente em {label}.",
                )
                self.assertRegex(
                    plain,
                    INDEPENDENT_BRANCHES_CONTINUE_RE,
                    f"Continuidade normal de ramos independentes do DAG ausente em {label}.",
                )

    def test_progress_tracker_single_writer_and_no_worker_writes(self) -> None:
        """TC09 (AC8): single-writer do progress-tracker, schema 1.0, lock POSIX e proibição de escrita por workers."""
        progress_text = _read_text(PROGRESS_TRACKER_SKILL_PATH)

        # 1. Schema 1.0 e exatamente 3 estados (todo, in-progress, done) preservados
        file_schema_section = _extract_markdown_section(
            progress_text,
            r"File\s+schema",
            level=2,
        )
        schema_blocks = _extract_fenced_blocks(file_schema_section, lang="json")
        with self.subTest(doc=_rel(PROGRESS_TRACKER_SKILL_PATH), check="schema_1_0_and_three_statuses"):
            self.assertTrue(
                schema_blocks,
                "Bloco de exemplo ```json do schema ausente em progress-tracker/SKILL.md.",
            )
            schema_example = json.loads(schema_blocks[0])
            self.assertIsInstance(schema_example, dict)
            assert isinstance(schema_example, dict)
            self.assertEqual(
                schema_example.get("version"),
                "1.0",
                'Versão do schema em progress-tracker/SKILL.md deve permanecer exatamente "1.0".',
            )
            self.assertIn(
                '"version": "1.0"',
                file_schema_section,
                'Literal \'"version": "1.0"\' deve permanecer preservado em File schema.',
            )
            schema_plain = _plain_normalized(file_schema_section)
            self.assertRegex(
                schema_plain,
                PROGRESS_THREE_STATUS_RULE_RE,
                "Regra estrita dos 3 estados (todo, in-progress, done) deve permanecer intacta em File schema.",
            )

        status_section = _extract_markdown_section(
            progress_text,
            r"Status\s+semantics",
            level=2,
        )
        with self.subTest(doc=_rel(PROGRESS_TRACKER_SKILL_PATH), check="status_semantics"):
            for status in PROGRESS_TRACKER_STATUSES:
                self.assertIn(
                    f"`{status}`",
                    status_section,
                    f"Status canônico `{status}` ausente em Status semantics.",
                )
            self.assertIn(
                "orchestrator-builder",
                status_section,
                "Semântica de status de orchestrator-builder ausente em Status semantics.",
            )

        # 2. Lock POSIX (mkdir docs/prd_map_progress.lock) preservado
        write_protocol_section = _extract_markdown_section(
            progress_text,
            r"Write\s+protocol",
            level=2,
        )
        with self.subTest(doc=_rel(PROGRESS_TRACKER_SKILL_PATH), check="posix_lock_protocol"):
            self.assertIn(
                "mkdir docs/prd_map_progress.lock",
                write_protocol_section,
                "Lock POSIX via 'mkdir docs/prd_map_progress.lock' ausente em Write protocol.",
            )
            self.assertIn(
                "mv docs/prd_map_progress.json.tmp docs/prd_map_progress.json",
                write_protocol_section,
                "Renomeação atômica do roadmap ausente em Write protocol.",
            )
            self.assertIn(
                "rm -rf docs/prd_map_progress.lock",
                write_protocol_section,
                "Liberação do lock POSIX ausente em Write protocol.",
            )

        # 3. Single-writer: Allowed writers (single-project) e Forbidden writers
        single_project_section = _extract_markdown_section(
            progress_text,
            r"Escritores\s+no\s+modo\s+single-project",
            level=3,
        )
        allowed_marker = "**Allowed writers**"
        forbidden_marker = "**Forbidden writers**"
        allowed_pos = single_project_section.find(allowed_marker)
        forbidden_pos = single_project_section.find(forbidden_marker)
        self.assertNotEqual(allowed_pos, -1, "Bloco '**Allowed writers**' ausente em progress-tracker/SKILL.md.")
        self.assertNotEqual(forbidden_pos, -1, "Bloco '**Forbidden writers**' ausente em progress-tracker/SKILL.md.")
        self.assertLess(
            allowed_pos,
            forbidden_pos,
            "'**Allowed writers**' deve preceder '**Forbidden writers**'.",
        )
        allowed_block = single_project_section[allowed_pos:forbidden_pos]
        forbidden_block = single_project_section[forbidden_pos:]

        with self.subTest(doc=_rel(PROGRESS_TRACKER_SKILL_PATH), check="allowed_writers_orchestrator"):
            for writer in ("prd-builder", "spec-builder", "feature-builder", "orchestrator-builder"):
                self.assertIn(
                    f"| `{writer}` |",
                    allowed_block,
                    f"Linha de `{writer}` ausente na tabela Allowed writers.",
                )
            orch_rows = [
                line
                for line in allowed_block.splitlines()
                if line.strip().startswith("| `orchestrator-builder` |")
            ]
            self.assertEqual(
                len(orch_rows),
                1,
                "Tabela Allowed writers deve conter exatamente uma linha para `orchestrator-builder`.",
            )
            orch_row = orch_rows[0]
            orch_row_plain = _plain_normalized(orch_row)
            self.assertRegex(
                orch_row_plain,
                ORCHESTRATOR_ALLOWED_SINGLE_ONLY_RE,
                "Entrada de orchestrator-builder em Allowed writers deve restringir escopo exclusivamente ao modo single-project.",
            )
            self.assertRegex(
                orch_row_plain,
                ORCHESTRATOR_NO_SOLUTION_OR_CONCURRENT_WRITER_RE,
                "Entrada de orchestrator-builder deve proibir uso em mode=solution e em concorrência com spec-builder ou feature-builder.",
            )
            for field in ("specPath", "status", "note", "updatedAt", "decisions"):
                self.assertIn(
                    f"`{field}`",
                    orch_row,
                    f"Campo permitido `{field}` ausente na entrada de orchestrator-builder em Allowed writers.",
                )
            self.assertIn(
                "mkdir docs/prd_map_progress.lock",
                orch_row,
                "Entrada de orchestrator-builder deve exigir o lock POSIX 'mkdir docs/prd_map_progress.lock'.",
            )
            self.assertIn(
                "spec-worker",
                orch_row,
                "Entrada de orchestrator-builder deve vedar escrita por spec-worker.",
            )
            self.assertIn(
                "work-unit",
                orch_row,
                "Entrada de orchestrator-builder deve vedar escrita por workers work-unit.",
            )

        forbidden_plain = _plain_normalized(forbidden_block)
        with self.subTest(doc=_rel(PROGRESS_TRACKER_SKILL_PATH), check="forbidden_writers"):
            self.assertRegex(
                forbidden_plain,
                FORBIDDEN_WORKERS_ROADMAP_WRITE_RE,
                "Forbidden writers deve proibir explicitamente escrita em docs/prd_map_progress.json por spec-worker e workers work-unit.",
            )
            self.assertRegex(
                forbidden_plain,
                FORBIDDEN_ORCHESTRATOR_IN_SOLUTION_RE,
                "Forbidden writers deve proibir explicitamente orchestrator-builder de escrever em docs/prd_map_progress.json em mode=solution.",
            )
            self.assertIn(
                "Any sub-agent dispatched in parallel",
                forbidden_block,
                "Proibição geral de escrita por subagentes paralelos deve permanecer em Forbidden writers.",
            )

    def test_sdd_builder_on_demand_routing_parity_three_trees(self) -> None:
        """TC10 (AC9): paridade nas 3 árvores de sdd-builder, frontmatters por host e precedência de solução."""
        claude_text = _read_text(CLAUDE_SDD_BUILDER_PATH)
        copilot_text = _read_text(COPILOT_SDD_BUILDER_PATH)
        antigravity_text = _read_text(ANTIGRAVITY_SDD_BUILDER_PATH)

        claude_fm_raw, claude_body = _split_frontmatter_and_body(claude_text, CLAUDE_SDD_BUILDER_PATH)
        copilot_fm_raw, copilot_body = _split_frontmatter_and_body(copilot_text, COPILOT_SDD_BUILDER_PATH)
        antigravity_fm_raw, antigravity_body = _split_frontmatter_and_body(
            antigravity_text,
            ANTIGRAVITY_SDD_BUILDER_PATH,
        )

        claude_scalars, claude_lists = _parse_frontmatter_structure(claude_fm_raw)
        copilot_scalars, copilot_lists = _parse_frontmatter_structure(copilot_fm_raw)
        antigravity_scalars, antigravity_lists = _parse_frontmatter_structure(antigravity_fm_raw)

        # 1. Frontmatter Claude/Cursor (agents/sdd-builder.md)
        with self.subTest(doc=_rel(CLAUDE_SDD_BUILDER_PATH), check="claude_frontmatter"):
            self.assertEqual(claude_scalars.get("name"), "sdd-builder")
            self.assertIn(
                "sdd-builder-plugin:orchestrator-builder",
                claude_lists.get("skills", []),
                "skills: de agents/sdd-builder.md deve conter 'sdd-builder-plugin:orchestrator-builder'.",
            )
            self.assertIn(
                "sdd-builder-plugin:solution-builder",
                claude_lists.get("skills", []),
                "skills: de agents/sdd-builder.md deve preservar 'sdd-builder-plugin:solution-builder'.",
            )

        # 2. Frontmatter Antigravity (antigravity-agents/sdd-builder.md)
        with self.subTest(doc=_rel(ANTIGRAVITY_SDD_BUILDER_PATH), check="antigravity_frontmatter"):
            self.assertEqual(antigravity_scalars.get("name"), "sdd-builder")
            self.assertIn(
                "sdd-builder-plugin:orchestrator-builder",
                antigravity_lists.get("skills", []),
                "skills: de antigravity-agents/sdd-builder.md deve conter 'sdd-builder-plugin:orchestrator-builder'.",
            )
            self.assertNotIn(
                "tools",
                antigravity_scalars,
                "antigravity-agents/sdd-builder.md não pode declarar campo 'tools:' no frontmatter.",
            )
            self.assertNotIn(
                "tools",
                antigravity_lists,
                "antigravity-agents/sdd-builder.md não pode declarar lista 'tools:' no frontmatter.",
            )
            for forbidden_tool in CLAUDE_CODE_FORBIDDEN_TOOLS:
                self.assertNotRegex(
                    antigravity_fm_raw,
                    rf"\b{re.escape(forbidden_tool)}\b",
                    f"Ferramenta proibida do Claude Code {forbidden_tool!r} encontrada no frontmatter de antigravity-agents/sdd-builder.md.",
                )

        # 3. Frontmatter Copilot CLI (copilot-agents/sdd-builder.agent.md)
        with self.subTest(doc=_rel(COPILOT_SDD_BUILDER_PATH), check="copilot_frontmatter"):
            self.assertEqual(copilot_scalars.get("name"), "sdd-builder")
            self.assertNotIn(
                "model",
                copilot_scalars,
                "copilot-agents/sdd-builder.agent.md não pode conter campo 'model:'.",
            )
            self.assertNotIn(
                "skills",
                copilot_scalars,
                "copilot-agents/sdd-builder.agent.md não pode conter campo 'skills:'.",
            )
            self.assertNotIn(
                "skills",
                copilot_lists,
                "copilot-agents/sdd-builder.agent.md não pode conter lista 'skills:'.",
            )
            raw_copilot_tools = copilot_scalars.get("tools", "")
            self.assertTrue(
                raw_copilot_tools,
                "copilot-agents/sdd-builder.agent.md deve declarar campo 'tools' em formato JSON array.",
            )
            parsed_copilot_tools = json.loads(raw_copilot_tools)
            self.assertIsInstance(parsed_copilot_tools, list)
            assert isinstance(parsed_copilot_tools, list)
            self.assertTrue(
                parsed_copilot_tools and all(isinstance(t, str) and t == t.lower() for t in parsed_copilot_tools),
                "Campo 'tools' de copilot-agents/sdd-builder.agent.md deve ser lista JSON não vazia em minúsculas.",
            )

        # 4. Paridade byte-a-byte dos corpos nas 3 árvores
        with self.subTest(check="body_byte_for_byte_parity"):
            self.assertEqual(
                claude_body,
                copilot_body,
                "Corpo de copilot-agents/sdd-builder.agent.md diverge de agents/sdd-builder.md.",
            )
            self.assertEqual(
                claude_body,
                antigravity_body,
                "Corpo de antigravity-agents/sdd-builder.md diverge de agents/sdd-builder.md.",
            )

        # 5. Ordem estrita no corpo: Roteamento de solução -> Diagnóstico single-project -> orchestrator-builder
        with self.subTest(check="solution_precedence_before_on_demand_orchestrator"):
            solution_pos = claude_body.find("## Roteamento de solução")
            single_project_pos = claude_body.find("## Diagnóstico inicial do modo single-project")
            first_orchestrator_pos = claude_body.find("orchestrator-builder")

            self.assertNotEqual(solution_pos, -1, "Seção '## Roteamento de solução' ausente no corpo de sdd-builder.")
            self.assertNotEqual(
                single_project_pos,
                -1,
                "Seção '## Diagnóstico inicial do modo single-project' ausente no corpo de sdd-builder.",
            )
            self.assertNotEqual(
                first_orchestrator_pos,
                -1,
                "Referência a 'orchestrator-builder' ausente no corpo de sdd-builder.",
            )
            self.assertLess(
                solution_pos,
                single_project_pos,
                "'## Roteamento de solução' deve preceder o bloco single-project.",
            )
            self.assertLess(
                single_project_pos,
                first_orchestrator_pos,
                "Roteamento para 'orchestrator-builder' deve aparecer exclusivamente após o bloco single-project (nunca no bloco de solução).",
            )

            solution_section = _extract_markdown_section(
                claude_body,
                r"Roteamento\s+de\s+solu[çc][aã]o",
                level=2,
            )
            self.assertNotIn(
                "orchestrator-builder",
                solution_section,
                "Seção '## Roteamento de solução' não deve referenciar nem ser alterada por 'orchestrator-builder'.",
            )
            for multi_marker in (
                "solution-builder",
                "docs/solutions/*/solution.json",
                "sdd-solution-builder",
                "Não aplique o fallback inline local no contexto da solução",
            ):
                self.assertIn(
                    multi_marker,
                    solution_section,
                    f"Marcador do fluxo multiprojeto {multi_marker!r} ausente em '## Roteamento de solução'.",
                )

            routing_table = _extract_markdown_section(
                claude_body,
                r"Tabela\s+de\s+roteamento",
                level=2,
            )
            self.assertIn("sdd-builder-plugin:orchestrator-builder", routing_table)
            self.assertIn("sob demanda", routing_table)
            self.assertIn("exclusivo para projeto único", routing_table)

            pipeline_section = _extract_markdown_section(
                claude_body,
                r"Pipeline\s+cont[íi]nuo",
                level=3,
            )
            pipeline_plain = _plain_normalized(pipeline_section)
            for marker in (
                "sdd-builder-plugin:orchestrator-builder",
                "sob demanda",
                "sdd-solution-builder",
                "precedência absoluta",
                "scope=local-only",
            ):
                self.assertIn(
                    marker,
                    pipeline_section,
                    f"Marcador {marker!r} ausente na subseção de pipeline contínuo do corpo de sdd-builder.",
                )
            self.assertRegex(
                pipeline_plain,
                SDD_BUILDER_ORCH_NO_SOLUTION_RE,
                "Subseção de pipeline contínuo deve proibir acionamento de orchestrator-builder em mode=solution e diretório neutro.",
            )

    def test_cross_feature_integration_f01_f03_f04_f05_f06_f08_f09(self) -> None:
        """TC11 + TC12 (AC1–AC10): integração cruzada F01/F03/F04/F05/F06/F08 → F09."""
        orch_text = _read_text(ORCHESTRATOR_SKILL_PATH)
        dag_text = _read_text(DAG_SCHEDULER_PATH)
        spec_text = _read_text(SPEC_BUILDER_SKILL_PATH)
        feature_text = _read_text(FEATURE_BUILDER_SKILL_PATH)
        model_sel_text = _read_text(MODEL_SELECTION_PATH)
        parallel_text = _read_text(PARALLEL_EXECUTION_PATH)
        wave_text = _read_text(WAVE_EXECUTION_PATH)
        work_unit_text = _read_text(WORK_UNIT_SKILL_PATH)
        solution_text = _read_text(SOLUTION_BUILDER_SKILL_PATH)
        progress_text = _read_text(PROGRESS_TRACKER_SKILL_PATH)
        readme_text = _read_text(README_PATH)

        docs_by_path: Dict[Path, str] = {
            ORCHESTRATOR_SKILL_PATH: orch_text,
            DAG_SCHEDULER_PATH: dag_text,
            SPEC_BUILDER_SKILL_PATH: spec_text,
            FEATURE_BUILDER_SKILL_PATH: feature_text,
            MODEL_SELECTION_PATH: model_sel_text,
            PARALLEL_EXECUTION_PATH: parallel_text,
            WAVE_EXECUTION_PATH: wave_text,
            WORK_UNIT_SKILL_PATH: work_unit_text,
            SOLUTION_BUILDER_SKILL_PATH: solution_text,
        }

        # =====================================================================
        # TC11: Coerência ponta a ponta de precedência, DAG e fallback
        #       (F03/F04/F06/F08 -> F09)
        # =====================================================================
        terminology_matrix: Tuple[Tuple[str, Tuple[Path, ...]], ...] = (
            (
                "subagentToolRegistry",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    FEATURE_BUILDER_SKILL_PATH,
                    MODEL_SELECTION_PATH,
                    PARALLEL_EXECUTION_PATH,
                    WAVE_EXECUTION_PATH,
                ),
            ),
            (
                "dynamicSubagentFallback",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    SPEC_BUILDER_SKILL_PATH,
                    FEATURE_BUILDER_SKILL_PATH,
                    MODEL_SELECTION_PATH,
                    PARALLEL_EXECUTION_PATH,
                    WAVE_EXECUTION_PATH,
                ),
            ),
            (
                "tool-registry-fallback",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    SPEC_BUILDER_SKILL_PATH,
                    FEATURE_BUILDER_SKILL_PATH,
                    PARALLEL_EXECUTION_PATH,
                    WAVE_EXECUTION_PATH,
                ),
            ),
            (
                "define_subagent",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    SPEC_BUILDER_SKILL_PATH,
                    FEATURE_BUILDER_SKILL_PATH,
                    MODEL_SELECTION_PATH,
                    PARALLEL_EXECUTION_PATH,
                    WAVE_EXECUTION_PATH,
                ),
            ),
            (
                "Auto-Accept Policy",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    SPEC_BUILDER_SKILL_PATH,
                ),
            ),
            (
                "work-unit",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    FEATURE_BUILDER_SKILL_PATH,
                    PARALLEL_EXECUTION_PATH,
                    WAVE_EXECUTION_PATH,
                    WORK_UNIT_SKILL_PATH,
                    SOLUTION_BUILDER_SKILL_PATH,
                ),
            ),
            (
                "solution.json",
                (
                    ORCHESTRATOR_SKILL_PATH,
                    DAG_SCHEDULER_PATH,
                    SOLUTION_BUILDER_SKILL_PATH,
                ),
            ),
        )

        for term, expected_paths in terminology_matrix:
            for doc_path in expected_paths:
                with self.subTest(block="TC11", term=term, doc=_rel(doc_path)):
                    self.assertIn(
                        term,
                        docs_by_path[doc_path],
                        f"Termo canônico {term!r} ausente em {_rel(doc_path)}.",
                    )

        # Gatilho literal de erro de registro de ferramentas coerente entre F03/F04/F06/F09
        for doc_path in (
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            SPEC_BUILDER_SKILL_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            MODEL_SELECTION_PATH,
            PARALLEL_EXECUTION_PATH,
            WAVE_EXECUTION_PATH,
        ):
            with self.subTest(block="TC11", check="literal_tool_registry_error", doc=_rel(doc_path)):
                self.assertRegex(
                    _plain_normalized(docs_by_path[doc_path]),
                    LITERAL_TOOL_REGISTRY_ERROR_RE,
                    f"Gatilho literal 'unknown component: tool ... not found in registry' ausente em {_rel(doc_path)}.",
                )

        # Fórmula de teto efetivo min(max-workers, workerSlotCap) coerente em F04/F06/F09
        for doc_path in (
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            MODEL_SELECTION_PATH,
            PARALLEL_EXECUTION_PATH,
            WAVE_EXECUTION_PATH,
        ):
            with self.subTest(block="TC11", check="concurrency_cap_formula", doc=_rel(doc_path)):
                self.assertRegex(
                    _plain_normalized(docs_by_path[doc_path]),
                    CONCURRENCY_CAP_RE,
                    f"Fórmula canônica 'min(max-workers, workerSlotCap)' ausente em {_rel(doc_path)}.",
                )

        # Precedência de sonda de solução (docs/solutions/*/solution.json) coerente entre F08 e F09
        for probe_path in ("docs/solutions/*/solution.json", "./*/docs/solutions/*/solution.json"):
            for doc_path in (ORCHESTRATOR_SKILL_PATH, SOLUTION_BUILDER_SKILL_PATH):
                with self.subTest(block="TC11", check="solution_probe_parity", probe=probe_path, doc=_rel(doc_path)):
                    self.assertIn(
                        probe_path,
                        docs_by_path[doc_path],
                        f"Padrão de sonda {probe_path!r} ausente em {_rel(doc_path)}.",
                    )

        # Papéis canônicos do work-unit preservados sem divergência entre F04/F06 e F09
        for doc_path in (
            WORK_UNIT_SKILL_PATH,
            ORCHESTRATOR_SKILL_PATH,
            DAG_SCHEDULER_PATH,
            FEATURE_BUILDER_SKILL_PATH,
            PARALLEL_EXECUTION_PATH,
        ):
            with self.subTest(block="TC11", check="work_unit_roles", doc=_rel(doc_path)):
                for role in WORK_UNIT_ROLES:
                    self.assertIn(
                        role,
                        docs_by_path[doc_path],
                        f"Papel canônico {role!r} de work-unit ausente em {_rel(doc_path)}.",
                    )

        # Todas as referências Markdown relativas em skills/orchestrator-builder/SKILL.md
        # apontam para arquivos reais dentro de skills/
        orch_links = _extract_relative_markdown_links(orch_text)
        skills_dir_resolved = SKILLS_DIR.resolve()
        resolved_link_targets: Set[Path] = set()
        with self.subTest(block="TC11", check="orchestrator_markdown_links_in_skills"):
            self.assertTrue(
                orch_links,
                "Nenhum link Markdown relativo encontrado em skills/orchestrator-builder/SKILL.md.",
            )
            for target in orch_links:
                resolved = (ORCHESTRATOR_SKILL_PATH.parent / target).resolve()
                self.assertTrue(
                    resolved.is_file(),
                    f"Referência Markdown relativa quebrada em {_rel(ORCHESTRATOR_SKILL_PATH)}: {target!r} -> {resolved}.",
                )
                try:
                    resolved.relative_to(skills_dir_resolved)
                except ValueError as exc:
                    self.fail(
                        f"Referência Markdown relativa em {_rel(ORCHESTRATOR_SKILL_PATH)} aponta para fora de skills/: "
                        f"{target!r} -> {resolved} ({exc})."
                    )
                resolved_link_targets.add(resolved)

            expected_composed_targets: Tuple[Path, ...] = (
                SPEC_BUILDER_SKILL_PATH.resolve(),
                FEATURE_BUILDER_SKILL_PATH.resolve(),
                WORK_UNIT_SKILL_PATH.resolve(),
                PROGRESS_TRACKER_SKILL_PATH.resolve(),
                SOLUTION_BUILDER_SKILL_PATH.resolve(),
                MODEL_SELECTION_PATH.resolve(),
                PARALLEL_EXECUTION_PATH.resolve(),
                WAVE_EXECUTION_PATH.resolve(),
                DAG_SCHEDULER_PATH.resolve(),
            )
            for expected_target in expected_composed_targets:
                self.assertIn(
                    expected_target,
                    resolved_link_targets,
                    f"SKILL.md de orchestrator-builder deve referenciar explicitamente {_rel(expected_target)}.",
                )

        # =====================================================================
        # TC12: Coerência ponta a ponta de roadmap, roteamento e documentação
        #       (F01/F05 -> F09)
        # =====================================================================
        # 1. Consistência progress-tracker (Allowed writers com orchestrator-builder) <-> orchestrator-builder
        with self.subTest(block="TC12", check="progress_tracker_allowed_writers_alignment"):
            single_project_section = _extract_markdown_section(
                progress_text,
                r"Escritores\s+no\s+modo\s+single-project",
                level=3,
            )
            allowed_pos = single_project_section.find("**Allowed writers**")
            forbidden_pos = single_project_section.find("**Forbidden writers**")
            self.assertNotEqual(allowed_pos, -1)
            self.assertNotEqual(forbidden_pos, -1)
            self.assertLess(allowed_pos, forbidden_pos)
            allowed_block = single_project_section[allowed_pos:forbidden_pos]
            orch_rows = [
                line
                for line in allowed_block.splitlines()
                if line.strip().startswith("| `orchestrator-builder` |")
            ]
            self.assertEqual(
                len(orch_rows),
                1,
                "Allowed writers de progress-tracker/SKILL.md deve registrar orchestrator-builder.",
            )
            orch_row_plain = _plain_normalized(orch_rows[0])
            self.assertRegex(orch_row_plain, ORCHESTRATOR_ALLOWED_SINGLE_ONLY_RE)
            self.assertRegex(orch_row_plain, ORCHESTRATOR_NO_SOLUTION_OR_CONCURRENT_WRITER_RE)
            self.assertIn("mkdir docs/prd_map_progress.lock", orch_text)
            self.assertIn("mkdir docs/prd_map_progress.lock", orch_rows[0])

        # 2. Consistência wave-execution.md (extensão aditiva) <-> dag-scheduler.md
        with self.subTest(block="TC12", check="wave_execution_additive_extension_alignment"):
            wave_3_1_1 = _extract_markdown_section(
                wave_text,
                r"3\.1\.1\s+Extens[aã]o\s+Aditiva\s+para\s+Pipeline\s+Cont[íi]nuo",
                level=3,
            )
            for field_marker in ("pipeline_mode", "feature_states", "units[].stage"):
                self.assertIn(
                    field_marker,
                    wave_3_1_1,
                    f"Campo aditivo {field_marker!r} ausente na Seção 3.1.1 de {_rel(WAVE_EXECUTION_PATH)}.",
                )
            wave_3_1_1_links = _extract_relative_markdown_links(wave_3_1_1)
            wave_resolved_targets = {
                (WAVE_EXECUTION_PATH.parent / target).resolve()
                for target in wave_3_1_1_links
            }
            self.assertIn(
                DAG_SCHEDULER_PATH.resolve(),
                wave_resolved_targets,
                f"Seção 3.1.1 de {_rel(WAVE_EXECUTION_PATH)} deve apontar para {_rel(DAG_SCHEDULER_PATH)}.",
            )

            dag_6_1 = _extract_markdown_section(
                dag_text,
                r"6\.1\s+Campos\s+Aditivos\s+Retrocompat[íi]veis\s+de\s+`?ledger\.json`?",
                level=3,
            )
            dag_ledger = json.loads(_extract_fenced_blocks(dag_6_1, lang="json")[0])
            wave_ledgers = [
                json.loads(block)
                for block in _extract_fenced_blocks(wave_3_1_1, lang="json")
            ]
            self.assertTrue(
                wave_ledgers,
                f"Exemplo JSON aditivo ausente na Seção 3.1.1 de {_rel(WAVE_EXECUTION_PATH)}.",
            )
            wave_ledger = wave_ledgers[0]
            self.assertEqual(
                wave_ledger.get("pipeline_mode"),
                dag_ledger.get("pipeline_mode"),
                "pipeline_mode deve coincidir entre wave-execution.md e dag-scheduler.md.",
            )
            self.assertEqual(
                wave_ledger.get("pipeline_mode"),
                "continuous-spec-dev",
            )
            dag_state_keys = {
                k for entry in dag_ledger["feature_states"].values() for k in entry.keys()
            }
            wave_state_keys = {
                k for entry in wave_ledger["feature_states"].values() for k in entry.keys()
            }
            self.assertEqual(
                wave_state_keys,
                dag_state_keys,
                "Estrutura de feature_states deve coincidir entre wave-execution.md e dag-scheduler.md.",
            )
            self.assertEqual(
                {u.get("stage") for u in wave_ledger["units"]},
                {u.get("stage") for u in dag_ledger["units"]},
                "Valores de units[].stage devem coincidir entre wave-execution.md e dag-scheduler.md.",
            )

        # 3. Consistência sdd-builder nas 3 árvores com sdd-builder-plugin:orchestrator-builder
        with self.subTest(block="TC12", check="sdd_builder_three_trees_routing_alignment"):
            claude_fm_raw, claude_body = _split_frontmatter_and_body(
                _read_text(CLAUDE_SDD_BUILDER_PATH),
                CLAUDE_SDD_BUILDER_PATH,
            )
            _, copilot_body = _split_frontmatter_and_body(
                _read_text(COPILOT_SDD_BUILDER_PATH),
                COPILOT_SDD_BUILDER_PATH,
            )
            antigravity_fm_raw, antigravity_body = _split_frontmatter_and_body(
                _read_text(ANTIGRAVITY_SDD_BUILDER_PATH),
                ANTIGRAVITY_SDD_BUILDER_PATH,
            )
            _, claude_lists = _parse_frontmatter_structure(claude_fm_raw)
            _, antigravity_lists = _parse_frontmatter_structure(antigravity_fm_raw)

            self.assertIn("sdd-builder-plugin:orchestrator-builder", claude_lists.get("skills", []))
            self.assertIn("sdd-builder-plugin:orchestrator-builder", antigravity_lists.get("skills", []))
            self.assertEqual(claude_body, copilot_body)
            self.assertEqual(claude_body, antigravity_body)
            self.assertIn("sdd-builder-plugin:orchestrator-builder", claude_body)
            self.assertIn("sdd-solution-builder", claude_body)

        # 4. Consistência do README.md (7ª skill, comandos, tabela comparativa e 13 agentes)
        with self.subTest(block="TC12", check="readme_seventh_skill_and_invocations"):
            readme_plain = _plain_normalized(readme_text)
            self.assertRegex(
                readme_plain,
                r"7ª\s+skill\s+compartilhada",
                "README.md deve documentar orchestrator-builder como a 7ª skill compartilhada.",
            )
            for token in (
                "orchestrator-builder",
                "skills/orchestrator-builder/SKILL.md",
                "references/dag-scheduler.md",
                "/sdd-builder-plugin:orchestrator-builder",
                "sdd-orchestrator-builder",
            ):
                self.assertIn(
                    token,
                    readme_text,
                    f"Referência obrigatória {token!r} ausente em README.md.",
                )

            readme_links = _extract_relative_markdown_links(readme_text)
            readme_resolved_targets = {
                (README_PATH.parent / target).resolve()
                for target in readme_links
            }
            self.assertIn(
                ORCHESTRATOR_SKILL_PATH.resolve(),
                readme_resolved_targets,
                "README.md deve conter link relativo válido para skills/orchestrator-builder/SKILL.md.",
            )
            self.assertIn(
                DAG_SCHEDULER_PATH.resolve(),
                readme_resolved_targets,
                "README.md deve conter link relativo válido para skills/orchestrator-builder/references/dag-scheduler.md.",
            )

        with self.subTest(block="TC12", check="readme_mode_comparison_table"):
            comparison_section = _extract_markdown_section(
                readme_text,
                r"Quando\s+usar\s+cada\s+modo",
                level=2,
            )
            comparison_rows = [
                line for line in comparison_section.splitlines() if line.strip().startswith("|")
            ]
            solution_rows = [row for row in comparison_rows if "`solution-builder`" in row]
            orch_rows = [row for row in comparison_rows if "`orchestrator-builder`" in row]
            isolated_rows = [
                row
                for row in comparison_rows
                if "Etapas isoladas" in row and "`spec-builder`" in row and "`feature-builder`" in row
            ]
            self.assertEqual(
                len(solution_rows),
                1,
                "Tabela comparativa do README.md deve conter linha dedicada a solution-builder.",
            )
            self.assertEqual(
                len(orch_rows),
                1,
                "Tabela comparativa do README.md deve conter linha dedicada a orchestrator-builder.",
            )
            self.assertEqual(
                len(isolated_rows),
                1,
                "Tabela comparativa do README.md deve conter linha dedicada às etapas isoladas (spec-builder/feature-builder).",
            )
            self.assertRegex(
                _plain_normalized(solution_rows[0]).lower(),
                r"multiprojeto.*preced[êe]ncia\s+absoluta|preced[êe]ncia\s+absoluta.*multiprojeto",
                "Linha de solution-builder na tabela comparativa deve indicar escopo multiprojeto e precedência absoluta.",
            )
            orch_cmp_plain = _plain_normalized(orch_rows[0]).lower()
            self.assertIn(
                "projeto único",
                orch_cmp_plain,
                "Linha de orchestrator-builder na tabela comparativa deve delimitar escopo single-project.",
            )
            self.assertIn(
                "pipeline contínuo",
                orch_cmp_plain,
                "Linha de orchestrator-builder na tabela comparativa deve descrever pipeline contínuo Spec + Dev.",
            )
            self.assertIn(
                "mode=solution",
                orch_cmp_plain,
                "Linha de orchestrator-builder na tabela comparativa deve explicitar proibição em mode=solution.",
            )

        with self.subTest(block="TC12", check="readme_preserves_13_agents_without_14th"):
            agents_section = _extract_markdown_section(readme_text, r"Agentes", level=2)
            agents_plain = _plain_normalized(agents_section).lower()
            self.assertIn(
                "13 agentes sincronizados",
                agents_plain,
                "Seção '## Agentes' do README.md deve preservar a menção aos 13 agentes sincronizados.",
            )
            self.assertRegex(
                agents_plain,
                r"sem\s+(?:adicionar\s+um\s+)?14º\s+agente",
                "Seção '## Agentes' do README.md deve explicitar ausência de 14º agente.",
            )
            agent_table_rows = [
                line
                for line in agents_section.splitlines()
                if re.match(r"^\|\s*`sdd-[a-z0-9-]+`\s*\|", line.strip())
            ]
            self.assertEqual(
                len(agent_table_rows),
                EXPECTED_AGENT_COUNT,
                f"Tabela '## Agentes' do README.md deve listar exatamente {EXPECTED_AGENT_COUNT} agentes; "
                f"encontrados {len(agent_table_rows)}.",
            )
            self.assertFalse(
                any(
                    re.match(r"^\|\s*`sdd-orchestrator", row.strip())
                    for row in agent_table_rows
                ),
                "Tabela '## Agentes' do README.md não deve listar um 14º agente sdd-orchestrator-*.",
            )


if __name__ == "__main__":
    unittest.main()
