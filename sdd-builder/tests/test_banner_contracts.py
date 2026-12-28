"""Contratos determinísticos do banner em pixel art dos orquestradores SDD (F12).

Cobre TC01–TC22 de tests.md. TC23 é a descoberta unittest completa desta suíte
junto da regressão Python anterior. TC24 permanece verificação manual da primeira
resposta no chat e não entra nesta suíte automatizada.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = PLUGIN_ROOT / "skills"
PRD_PATH = PLUGIN_ROOT / "docs" / "PRD.md"
SPEC_PATH = PLUGIN_ROOT / "docs" / "F12-banner-em-pixel-art-dos-orquestradores-sdd" / "spec.md"
README_PATH = PLUGIN_ROOT / "README.md"
BANNER_PATH = SKILLS_DIR / "solution-builder" / "references" / "banner.md"
BANNER_SVG_PATH = PLUGIN_ROOT / "assets" / "banner.svg"
LOGO_SVG_PATH = PLUGIN_ROOT / "assets" / "logo.svg"
RICH_BANNER_SVG_URL = (
    "https://raw.githubusercontent.com/ArquitetoMovel/markv-ai-plugins/main/sdd-builder/assets/banner.svg"
)
RICH_WEB_HOSTS: Tuple[str, ...] = (
    "ChatGPT",
    "Claude Desktop",
    "Grok Build",
    "Antigravity 2",
)
SOLUTION_SKILL_PATH = SKILLS_DIR / "solution-builder" / "SKILL.md"
ORCHESTRATOR_SKILL_PATH = SKILLS_DIR / "orchestrator-builder" / "SKILL.md"
PACKAGING_SCRIPT = PLUGIN_ROOT / "scripts" / "antigravity_packaging.py"
OPENCODE_RESOURCES = PLUGIN_ROOT / "opencode" / "src" / "resources.ts"
OPENCODE_BUILD = PLUGIN_ROOT / "opencode" / "scripts" / "build.mjs"
OPENCODE_ASSETS = PLUGIN_ROOT / "opencode" / "dist" / "assets"

EXPECTED_AGENT_COUNT = 13
EXPECTED_SKILL_COUNT = 7
EXPECTED_OPENCODE_RESOURCE_COUNT = 8
EXPECTED_BANNER_LINES = 13
ALLOWED_BANNER_CHARS = frozenset(" █▀▄▓")
DISTINCTIVE_SILHOUETTE = "▄▄▄▄▄▄██▄▄▄▄▄▄"
DISTINCTIVE_SDD = "▄█████▄  ██████▄  ██████▄"
BANNER_ANTENNA_LINE = "          ▄▄"

SHARED_SKILLS: Tuple[str, ...] = (
    "solution-builder",
    "prd-builder",
    "spec-builder",
    "feature-builder",
    "work-unit",
    "progress-tracker",
    "orchestrator-builder",
)
EXCLUDED_SKILLS: Tuple[str, ...] = (
    "prd-builder",
    "spec-builder",
    "feature-builder",
    "work-unit",
    "progress-tracker",
)
EXCLUDED_AGENT_SLUGS: Tuple[str, ...] = (
    "sdd-prd-builder",
    "sdd-spec-builder",
    "sdd-feature-builder",
    "sdd-dotnet-specialist",
    "sdd-go-specialist",
    "sdd-java-specialist",
    "sdd-node-angular-specialist",
    "sdd-plsql-specialist",
    "sdd-python-specialist",
    "sdd-swift-specialist",
    "sdd-test-specialist",
)
AGENT_TREES: Tuple[Tuple[str, str], ...] = (
    ("agents", ".md"),
    ("copilot-agents", ".agent.md"),
    ("antigravity-agents", ".md"),
)
COORDINATOR_SLUGS: Tuple[str, ...] = ("sdd-builder", "sdd-solution-builder")
PHYSICAL_HOSTS: Tuple[str, ...] = (
    "Claude Code",
    "Cursor",
    "GitHub Copilot CLI",
    "OpenCode",
    "Antigravity CLI",
)
TEXT_FENCE_RE = re.compile(
    r"(?ms)^```text[ \t]*\r?\n(.*?)^```[ \t]*\r?$",
)
FRONTMATTER_SPLIT_RE = re.compile(
    r"\A---(?:\r?\n)(.*?)^---(?:\r?\n|\Z)",
    re.DOTALL | re.MULTILINE,
)
TOOLS_KEY_RE = re.compile(r"(?m)^\s*tools\s*:")
IMAGE_SUFFIXES: Tuple[str, ...] = (".png", ".svg", ".gif", ".jpg", ".jpeg", ".webp")
SUBPROCESS_TIMEOUT_S = 60


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def split_frontmatter(content: str) -> Tuple[str, str]:
    match = FRONTMATTER_SPLIT_RE.match(content)
    if match is None:
        raise AssertionError("Frontmatter YAML ausente ou delimitadores '---' inválidos.")
    return match.group(1), content[match.end() :]


def agent_path(tree: str, slug: str, suffix: str) -> Path:
    return PLUGIN_ROOT / tree / f"{slug}{suffix}"


def iter_agent_files() -> Iterable[Path]:
    for tree, suffix in AGENT_TREES:
        folder = PLUGIN_ROOT / tree
        pattern = f"sdd-*{suffix}"
        yield from sorted(folder.glob(pattern))


def extract_text_blocks(markdown: str) -> List[str]:
    """Extrai o conteúdo interno de cada cerca ```text, normalizando só a cerca."""
    blocks: List[str] = []
    for match in TEXT_FENCE_RE.finditer(markdown):
        inner = match.group(1)
        if inner.endswith("\n"):
            inner = inner[:-1]
        if inner.endswith("\r"):
            inner = inner[:-1]
        blocks.append(inner)
    return blocks


def is_canonical_banner_candidate(block: str) -> bool:
    lines = block.splitlines()
    if len(lines) != EXPECTED_BANNER_LINES:
        return False
    if not lines or lines[0] != BANNER_ANTENNA_LINE:
        return False
    return all(set(line) <= ALLOWED_BANNER_CHARS for line in lines)


def extract_canonical_banner_block(markdown: str) -> Optional[str]:
    for block in extract_text_blocks(markdown):
        if is_canonical_banner_candidate(block):
            return block
    return None


def extract_prd_canonical_banner(prd_text: str) -> str:
    marker = "### F12. Banner em pixel art dos orquestradores SDD"
    start = 0
    while True:
        index = prd_text.find(marker, start)
        if index < 0:
            raise AssertionError(
                "Bloco canônico da Seção 6 F12 ausente em docs/PRD.md."
            )
        next_heading = prd_text.find("\n### ", index + len(marker))
        section = prd_text[index:] if next_heading < 0 else prd_text[index:next_heading]
        block = extract_canonical_banner_block(section)
        if block is not None:
            return block
        start = index + len(marker)


def plain(text: str) -> str:
    """Colapsa quebras de linha e espaços, preservando o restante do contrato."""
    return " ".join(text.split())


def contains_banner_art(text: str) -> bool:
    if extract_canonical_banner_block(text) is not None:
        return True
    return DISTINCTIVE_SILHOUETTE in text or DISTINCTIVE_SDD in text


def skill_tree_files(skill_name: str) -> List[Path]:
    root = SKILLS_DIR / skill_name
    return sorted(path for path in root.rglob("*") if path.is_file())


def list_skill_dirs() -> List[str]:
    return sorted(
        entry.name
        for entry in SKILLS_DIR.iterdir()
        if entry.is_dir() and (entry / "SKILL.md").is_file()
    )


def run_packaging(args: Sequence[str]) -> Tuple[subprocess.CompletedProcess[str], Dict[str, object]]:
    proc = subprocess.run(
        [sys.executable, str(PACKAGING_SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=SUBPROCESS_TIMEOUT_S,
        cwd=str(PLUGIN_ROOT),
    )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"Saída de antigravity_packaging.py não é JSON (rc={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        ) from exc
    if not isinstance(payload, dict):
        raise AssertionError("JSON de empacotamento deve ser um objeto.")
    return proc, payload


class TestBannerContracts(unittest.TestCase):
    """Contratos F12: identidade do desenho, exclusão, paridade e empacotamento."""

    @classmethod
    def setUpClass(cls) -> None:
        if not PRD_PATH.is_file():
            raise AssertionError(f"PRD ausente: {PRD_PATH}")
        cls.prd_text = read_utf8(PRD_PATH)
        cls.prd_banner = extract_prd_canonical_banner(cls.prd_text)

    def _assert_charset(self, block: str, label: str) -> None:
        for index, line in enumerate(block.splitlines(), start=1):
            unexpected = sorted(set(line) - ALLOWED_BANNER_CHARS)
            self.assertEqual(
                unexpected,
                [],
                f"Charset inválido na linha {index} de {label}: {unexpected!r}",
            )

    def _assert_banner_identity(self, markdown: str, label: str) -> str:
        block = extract_canonical_banner_block(markdown)
        self.assertIsNotNone(
            block,
            f"BAN001: bloco canônico ```text ausente em {label}",
        )
        assert block is not None
        self.assertEqual(
            block.splitlines(),
            self.prd_banner.splitlines(),
            f"BAN003: desenho divergente do PRD Seção 6 em {label}",
        )
        self.assertEqual(
            len(block.splitlines()),
            EXPECTED_BANNER_LINES,
            f"{label} deve ter exatamente 13 linhas no desenho canônico.",
        )
        self._assert_charset(block, label)
        self.assertIn(DISTINCTIVE_SDD, block, f"Texto SDD em pixel art ausente em {label}")
        self.assertIn(
            DISTINCTIVE_SILHOUETTE,
            block,
            f"Silhueta distintiva do robô ausente em {label}",
        )
        return block

    def _assert_no_banner_art(self, text: str, label: str) -> None:
        self.assertFalse(
            contains_banner_art(text),
            f"BAN002: desenho canônico encontrado em {label}",
        )

    def _coordinator_bodies(self, slug: str) -> List[Tuple[str, str]]:
        bodies: List[Tuple[str, str]] = []
        for tree, suffix in AGENT_TREES:
            path = agent_path(tree, slug, suffix)
            self.assertTrue(path.is_file(), f"Agente ausente: {path}")
            _frontmatter, body = split_frontmatter(read_utf8(path))
            bodies.append((str(path.relative_to(PLUGIN_ROOT)), body))
        return bodies

    def test_canonical_banner_matches_prd_drawing(self) -> None:
        """TC01: banner.md contém o bloco literal da Seção 6; 13 linhas; charset."""
        self.assertTrue(BANNER_PATH.is_file(), f"Referência ausente: {BANNER_PATH}")
        banner_text = read_utf8(BANNER_PATH)
        block = self._assert_banner_identity(banner_text, "references/banner.md")
        self._assert_banner_identity(read_utf8(SPEC_PATH), "F12/spec.md")
        self.assertEqual(block.splitlines()[0], BANNER_ANTENNA_LINE)
        self.assertEqual(len(self.prd_banner.splitlines()), EXPECTED_BANNER_LINES)
        self._assert_charset(self.prd_banner, "PRD Seção 6 F12")
        self.assertIn("sdd-orchestrator-canonical", banner_text)
        self.assertIn("unicode-blocks", banner_text)

    def test_orchestrator_builder_first_response_emits_canonical_banner(self) -> None:
        """TC02: orchestrator-builder exige o banner na primeira resposta, antes do Passo 0."""
        skill = read_utf8(ORCHESTRATOR_SKILL_PATH)
        self._assert_banner_identity(skill, "orchestrator-builder/SKILL.md")
        banner_pos = skill.find("## Banner canônico na primeira resposta")
        step0_pos = skill.find("## Passo 0:")
        self.assertNotEqual(banner_pos, -1, "Seção de banner ausente em orchestrator-builder.")
        self.assertNotEqual(step0_pos, -1, "Passo 0 ausente em orchestrator-builder.")
        self.assertLess(
            banner_pos,
            step0_pos,
            "A emissão do banner deve preceder o Passo 0.",
        )
        lowered = skill.lower()
        self.assertIn("primeira resposta", lowered)
        self.assertIn("cada invocação", lowered)
        self.assertIn("antes", lowered)
        self.assertIn("passo 0", lowered)
        self.assertIn("banner.md", skill)
        block_pos = skill.find(BANNER_ANTENNA_LINE)
        self.assertNotEqual(block_pos, -1)
        self.assertLess(block_pos, step0_pos, "O desenho deve aparecer antes do Passo 0.")

    def test_solution_builder_first_response_emits_canonical_banner(self) -> None:
        """TC03: solution-builder exige o mesmo banner na primeira resposta."""
        skill = read_utf8(SOLUTION_SKILL_PATH)
        self._assert_banner_identity(skill, "solution-builder/SKILL.md")
        banner_pos = skill.find("## Banner canônico na primeira resposta")
        discovery_pos = skill.find("## Entrada, descoberta e eleição do líder")
        self.assertNotEqual(banner_pos, -1, "Seção de banner ausente em solution-builder.")
        self.assertNotEqual(discovery_pos, -1, "Seção de descoberta ausente em solution-builder.")
        self.assertLess(
            banner_pos,
            discovery_pos,
            "A emissão do banner deve preceder descoberta, entrevista ou diagnóstico.",
        )
        lowered = skill.lower()
        self.assertIn("primeira resposta", lowered)
        self.assertIn("cada invocação", lowered)
        self.assertIn("references/banner.md", skill)
        self.assertTrue(
            "descoberta" in lowered or "entrevista" in lowered,
            "solution-builder deve exigir o banner antes de descoberta ou entrevista.",
        )

    def test_both_orchestrators_share_identical_banner_block(self) -> None:
        """TC04: blocos da referência e das duas skills são idênticos entre si e ao PRD."""
        reference = self._assert_banner_identity(read_utf8(BANNER_PATH), "banner.md")
        solution = self._assert_banner_identity(
            read_utf8(SOLUTION_SKILL_PATH),
            "solution-builder/SKILL.md",
        )
        orchestrator = self._assert_banner_identity(
            read_utf8(ORCHESTRATOR_SKILL_PATH),
            "orchestrator-builder/SKILL.md",
        )
        self.assertEqual(reference.splitlines(), solution.splitlines())
        self.assertEqual(reference.splitlines(), orchestrator.splitlines())
        self.assertEqual(solution.splitlines(), orchestrator.splitlines())
        self.assertEqual(reference.splitlines(), self.prd_banner.splitlines())

    def test_excluded_skills_do_not_contain_banner(self) -> None:
        """TC05: skills excluídas e suas referências não contêm o desenho."""
        for skill_name in EXCLUDED_SKILLS:
            files = skill_tree_files(skill_name)
            self.assertTrue(files, f"Skill excluída ausente: {skill_name}")
            for path in files:
                self._assert_no_banner_art(
                    read_utf8(path),
                    str(path.relative_to(PLUGIN_ROOT)),
                )

    def test_excluded_agents_and_specialists_do_not_contain_banner(self) -> None:
        """TC06: especialistas e agentes de etapa nas 3 árvores não contêm o desenho."""
        for slug in EXCLUDED_AGENT_SLUGS:
            for tree, suffix in AGENT_TREES:
                path = agent_path(tree, slug, suffix)
                self.assertTrue(path.is_file(), f"Agente ausente: {path}")
                _frontmatter, body = split_frontmatter(read_utf8(path))
                self._assert_no_banner_art(body, str(path.relative_to(PLUGIN_ROOT)))

    def test_sdd_builder_emits_banner_only_when_routing_to_orchestrators(self) -> None:
        """TC07: sdd-builder condiciona o banner à condução dos orquestradores."""
        diagnosis_heading = "## Diagnóstico inicial do modo single-project"
        for label, body in self._coordinator_bodies("sdd-builder"):
            self._assert_no_banner_art(body, label)
            self.assertIn("Banner canônico somente na condução dos orquestradores", body)
            self.assertIn("não embute o desenho", body)
            self.assertIn("solution-builder", body)
            self.assertTrue(
                "pipeline contínuo" in body or "Spec + Dev" in body or "orchestrator-builder" in body,
                f"{label} deve condicionar o banner à condução do pipeline contínuo ou do orquestrador.",
            )
            self.assertIn("somente quando a sessão passar a conduzir", body)
            self.assertIn("Diagnóstico, status de roadmap", body)
            self.assertIn("permanecem sem banner", body)
            diagnosis_pos = body.find(diagnosis_heading)
            self.assertNotEqual(
                diagnosis_pos,
                -1,
                f"{label} deve preservar o heading de diagnóstico single-project.",
            )
            prefix = body[:diagnosis_pos]
            self.assertNotIn(
                "orchestrator-builder",
                prefix,
                f"{label} não pode citar o literal orchestrator-builder antes de {diagnosis_heading}.",
            )
            self.assertIn("primeira resposta dessa condução inclui o banner", body)

    def test_solution_builder_agent_instructs_first_response_banner(self) -> None:
        """TC08: sdd-solution-builder instrui o banner da skill na primeira resposta."""
        bodies = self._coordinator_bodies("sdd-solution-builder")
        canonical_body = bodies[0][1]
        for label, body in bodies:
            self._assert_no_banner_art(body, label)
            self.assertEqual(
                body,
                canonical_body,
                f"Corpo de {label} diverge do canônico agents/sdd-solution-builder.md.",
            )
            self.assertIn("primeira resposta", body.lower())
            self.assertIn("banner", body.lower())
            self.assertIn("solution-builder", body)
            self.assertIn("references/banner.md", body)
            self.assertIn("Não embuta o desenho", body)
            self.assertIn("antes", body.lower())

    def test_subsequent_responses_do_not_repeat_banner(self) -> None:
        """TC09: referência e as duas skills proíbem repetição na mesma invocação."""
        documents = (
            (BANNER_PATH, "banner.md"),
            (SOLUTION_SKILL_PATH, "solution-builder/SKILL.md"),
            (ORCHESTRATOR_SKILL_PATH, "orchestrator-builder/SKILL.md"),
        )
        for path, label in documents:
            text = read_utf8(path)
            lowered = text.lower()
            self.assertIn("mesma invocação", lowered, f"{label} deve citar a mesma invocação.")
            self.assertTrue(
                "não repetem o banner" in lowered or "não repetem" in lowered,
                f"{label} deve proibir repetição do banner.",
            )
            self.assertIn("respostas subsequentes", lowered)

    def test_workers_must_not_emit_banner(self) -> None:
        """TC10: skills orquestradoras proíbem banner em spec-worker e work-unit."""
        for path, label in (
            (SOLUTION_SKILL_PATH, "solution-builder/SKILL.md"),
            (ORCHESTRATOR_SKILL_PATH, "orchestrator-builder/SKILL.md"),
            (BANNER_PATH, "banner.md"),
        ):
            text = read_utf8(path)
            collapsed = plain(text)
            lowered = collapsed.lower()
            self.assertIn("spec-worker", collapsed, f"{label} deve citar spec-worker.")
            self.assertIn("work-unit", collapsed, f"{label} deve citar work-unit.")
            self.assertTrue(
                "nunca emitem o banner" in lowered or "não emitem o banner" in lowered,
                f"{label} deve proibir banner em workers.",
            )
            self.assertTrue(
                "janelas filhas" in lowered or "resumo" in lowered,
                f"{label} deve exigir resumo sem o desenho nas janelas filhas.",
            )

    def test_optional_ansi_does_not_replace_unicode_silhouette(self) -> None:
        """TC11: ANSI é opcional e a silhueta Unicode permanece imutável."""
        text = read_utf8(BANNER_PATH)
        lowered = text.lower()
        self.assertIn("ansi", lowered)
        self.assertIn("opcional", lowered)
        self.assertIn("silhueta", lowered)
        self.assertTrue(
            "nunca é falha" in lowered or "ausência de ansi nunca é falha" in lowered,
            "A ausência de ANSI não pode ser tratada como falha.",
        )
        self.assertTrue(
            "redesenhar" in lowered or "nunca redesenha" in lowered,
            "ANSI não pode redesenhar a silhueta.",
        )
        self.assertIn("unicode", lowered)
        self._assert_banner_identity(text, "banner.md")

    def test_primary_format_is_unicode_not_raster_emoji_or_ascii(self) -> None:
        """TC12: formato principal é Unicode; raster/emoji/ASCII e imagem obrigatória são proibidos."""
        text = read_utf8(BANNER_PATH)
        lowered = text.lower()
        self.assertIn("blocos unicode", lowered)
        self.assertIn("raster", lowered)
        self.assertIn("emoji", lowered)
        self.assertIn("ascii", lowered)
        self.assertTrue(
            "proibido" in lowered or "é proibido" in lowered,
            "A referência deve proibir formato principal alternativo.",
        )
        self.assertIn("png", lowered)
        self.assertIn("svg", lowered)
        self.assertIn("gif", lowered)
        self.assertIn("image_required", text)
        self.assertIn("`false`", text)
        allowed_plugin_visual_assets = {LOGO_SVG_PATH, BANNER_SVG_PATH}
        image_hits = [
            path
            for path in PLUGIN_ROOT.rglob("*")
            if path.is_file()
            and path.suffix.lower() in IMAGE_SUFFIXES
            and path not in allowed_plugin_visual_assets
        ]
        self.assertEqual(
            image_hits,
            [],
            f"BAN007: arquivo de imagem inesperado encontrado no plugin: {image_hits}",
        )

    def test_packaging_keeps_thirteen_agents_seven_skills_five_hosts(self) -> None:
        """TC13: 13 agentes, 7 skills, sem 14º agente, --check --json ok."""
        for tree, suffix in AGENT_TREES:
            files = sorted((PLUGIN_ROOT / tree).glob(f"sdd-*{suffix}"))
            self.assertEqual(
                len(files),
                EXPECTED_AGENT_COUNT,
                f"{tree} deve conter exatamente 13 agentes.",
            )
            slugs = {path.name[: -len(suffix)] for path in files}
            self.assertNotIn("sdd-orchestrator-builder", slugs)
            self.assertEqual(len(slugs), EXPECTED_AGENT_COUNT)
        skill_dirs = list_skill_dirs()
        self.assertEqual(skill_dirs, sorted(SHARED_SKILLS))
        self.assertEqual(len(skill_dirs), EXPECTED_SKILL_COUNT)
        self.assertFalse((SKILLS_DIR / "banner").exists())
        packaging_source = read_utf8(PACKAGING_SCRIPT)
        self.assertIn("EXPECTED_SKILL_COUNT = 7", packaging_source)
        self.assertIn("EXPECTED_AGENT_COUNT = 13", packaging_source)
        proc, payload = run_packaging(["--check", "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(payload.get("status"), "ok")
        self.assertEqual(payload.get("errors"), [])
        checked = payload.get("checked")
        self.assertIsInstance(checked, dict)
        assert isinstance(checked, dict)
        self.assertEqual(checked.get("agent_count"), EXPECTED_AGENT_COUNT)
        self.assertIs(checked.get("opencode_package"), True)
        readme = read_utf8(README_PATH)
        for host in PHYSICAL_HOSTS:
            self.assertIn(host, readme)
        self.assertIn("13 agentes", readme)
        self.assertIn("7 skills", readme)

    def test_banner_charset_and_robot_landmarks(self) -> None:
        """TC14: simetria e traços do robô Retro Arcade e posição de SDD."""
        block = self._assert_banner_identity(read_utf8(BANNER_PATH), "banner.md")
        lines = block.splitlines()
        self._assert_charset(block, "banner.md")
        for number, line in enumerate(lines, start=1):
            robot = line[:22].ljust(22)
            self.assertEqual(robot, robot[::-1], f"Robô assimétrico na linha {number}.")
            if 7 <= number <= 11:
                self.assertEqual(len(line), 51)
                self.assertEqual(line[22:26], "    ")
            else:
                self.assertLessEqual(len(line), 22)
        self.assertEqual(lines[:4], [BANNER_ANTENNA_LINE, "         ████", "          ▀▀", "          ██"])
        self.assertEqual(lines[5], "  ▄████████████████▄")
        for line in lines[7:9]:
            self.assertEqual(line[:22], "████  ████  ████  ████", "Olhos ou orelhas alterados.")
        self.assertEqual(lines[10][:20], "  ██   ▀▄▄▄▄▄▄▀   ██", "Sorriso alterado.")
        self.assertEqual(lines[6][26:], DISTINCTIVE_SDD)
        self.assertNotIn("▓", block)

    def test_altered_or_missing_banner_fails_contract(self) -> None:
        """TC15: fixture com linha alterada ou skill sem bloco falha as asserções de identidade."""
        altered_lines = self.prd_banner.splitlines()
        altered_lines[3] = "          █▄"
        altered_block = "\n".join(altered_lines)
        altered_fixture = f"```text\n{altered_block}\n```\n"
        with self.assertRaises(AssertionError):
            self._assert_banner_identity(altered_fixture, "fixture-linha-alterada")
        extracted_altered = extract_canonical_banner_block(altered_fixture)
        self.assertIsNotNone(extracted_altered)
        assert extracted_altered is not None
        self.assertNotEqual(extracted_altered.splitlines(), self.prd_banner.splitlines())

        missing_skill = (
            "# Skill sem bloco\n\n"
            "Na primeira resposta emita o banner canônico da referência.\n"
        )
        with self.assertRaises(AssertionError):
            self._assert_banner_identity(missing_skill, "skill-sem-bloco")
        self.assertIsNone(extract_canonical_banner_block(missing_skill))

        canonical_fixture = f"```text\n{self.prd_banner}\n```\n"
        other_fixture = f"```text\n{altered_block}\n```\n"
        with self.assertRaises(AssertionError):
            left = self._assert_banner_identity(canonical_fixture, "fixture-canonica")
            right = self._assert_banner_identity(other_fixture, "fixture-divergente")
            self.assertEqual(left.splitlines(), right.splitlines())

    def test_sdd_builder_without_orchestrator_routing_has_no_banner_art(self) -> None:
        """TC16: corpos de sdd-builder nas 3 árvores não contêm o desenho."""
        for label, body in self._coordinator_bodies("sdd-builder"):
            self._assert_no_banner_art(body, label)
            self.assertNotIn(BANNER_ANTENNA_LINE, body)
            self.assertNotIn(DISTINCTIVE_SILHOUETTE, body)
            self.assertNotIn(DISTINCTIVE_SDD, body)
            self.assertIn("não embute o desenho", body)
            self.assertIn("permanecem sem banner", body)

    def test_redirect_and_block_first_responses_still_require_banner(self) -> None:
        """TC17: Passo 0, MP001 e blocked não dispensam o banner na primeira resposta."""
        orchestrator = read_utf8(ORCHESTRATOR_SKILL_PATH)
        solution = read_utf8(SOLUTION_SKILL_PATH)
        reference = read_utf8(BANNER_PATH)
        for text, label in (
            (orchestrator, "orchestrator-builder/SKILL.md"),
            (solution, "solution-builder/SKILL.md"),
            (reference, "banner.md"),
        ):
            lowered = text.lower()
            self.assertIn("primeira resposta", lowered, f"{label} deve exigir a primeira resposta.")
            self.assertIn("mp001", lowered, f"{label} deve citar MP001.")
            self.assertIn("blocked", lowered, f"{label} deve citar blocked.")
        self.assertIn("Passo 0", orchestrator)
        self.assertIn("redireciona", orchestrator.lower())
        self.assertIn("mesmo quando", orchestrator.lower())
        self.assertIn("Passo 0", reference)
        self.assertIn("entrevista", solution.lower())

    def test_new_invocation_emits_banner_again(self) -> None:
        """TC18: nova invocação ou rollover emite o banner; a mesma invocação não repete."""
        text = read_utf8(BANNER_PATH)
        lowered = text.lower()
        self.assertIn("mesma invocação", lowered)
        self.assertIn("nova invocação", lowered)
        self.assertIn("rollover", lowered)
        self.assertIn("não repetem o banner", lowered)
        self.assertIn("emite o banner uma vez", lowered)
        self.assertIn("first_response_of_invocation", text)

    def test_cross_feature_f06_f09_banner_only_on_orchestrators(self) -> None:
        """TC19: banner só nos dois orquestradores; contratos F06/F09 permanecem."""
        solution = read_utf8(SOLUTION_SKILL_PATH)
        orchestrator = read_utf8(ORCHESTRATOR_SKILL_PATH)
        self._assert_banner_identity(solution, "solution-builder/SKILL.md")
        self._assert_banner_identity(orchestrator, "orchestrator-builder/SKILL.md")
        self.assertIn("único escritor", solution)
        self.assertIn("três portões", solution)
        self.assertIn("docs/solutions/", solution)
        self.assertIn("## Passo 0:", orchestrator)
        self.assertIn("Precedência Absoluta de `solution-builder`", orchestrator)
        self.assertIn("single-writer", orchestrator)
        self.assertIn("DAG", orchestrator)
        self.assertIn("nunca", orchestrator.lower())
        self.assertIn("mode=solution", orchestrator)
        dag = read_utf8(SKILLS_DIR / "orchestrator-builder" / "references" / "dag-scheduler.md")
        self.assertIn("flat scheduler", dag.lower())
        self.assertIn("progress-tracker", dag)
        self.assertFalse(contains_banner_art(dag), "dag-scheduler.md não deve incorporar o desenho.")
        for skill_name in EXCLUDED_SKILLS:
            self._assert_no_banner_art(
                read_utf8(SKILLS_DIR / skill_name / "SKILL.md"),
                f"{skill_name}/SKILL.md",
            )
        self.assertIn("Não altera Passo 0, DAG", read_utf8(BANNER_PATH))

    def test_agent_body_parity_and_readme_banner_docs(self) -> None:
        """TC20: paridade byte-a-byte dos 2 agentes; README documenta o banner."""
        for slug in COORDINATOR_SLUGS:
            bodies = self._coordinator_bodies(slug)
            canonical = bodies[0][1]
            for label, body in bodies:
                self.assertEqual(body, canonical, f"Corpo divergente em {label}")
            antigravity = agent_path("antigravity-agents", slug, ".md")
            frontmatter, _body = split_frontmatter(read_utf8(antigravity))
            self.assertIsNone(
                TOOLS_KEY_RE.search(frontmatter),
                f"{antigravity.name} não pode declarar tools: no frontmatter.",
            )
        readme = read_utf8(README_PATH)
        self.assertIn("Banner em pixel art dos orquestradores", readme)
        self.assertIn("skills/solution-builder/references/banner.md", readme)
        self.assertIn("prd-builder", readme)
        self.assertIn("spec-builder", readme)
        self.assertIn("feature-builder", readme)
        self.assertIn("work-unit", readme)
        self.assertIn("progress-tracker", readme)
        self.assertIn("13 agentes", readme)
        self.assertIn("7 skills", readme)
        self.assertIn("5 empacotamentos", readme)
        self.assertIn("ANSI", readme)
        self.assertIn("Unicode", readme)
        self._assert_no_banner_art(readme, "README.md")

    def test_opencode_and_antigravity_regression_with_banner_reference(self) -> None:
        """TC21: bundle inclui banner.md; OpenCode permanece com 8 recursos e 13 agentes."""
        self.assertTrue(BANNER_PATH.is_file())
        proc, payload = run_packaging(["--check", "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(payload.get("status"), "ok")
        checked = payload.get("checked")
        self.assertIsInstance(checked, dict)
        assert isinstance(checked, dict)
        self.assertEqual(checked.get("agent_count"), EXPECTED_AGENT_COUNT)

        with tempfile.TemporaryDirectory(prefix="sdd-f12-banner-bundle-") as tmp:
            dest = Path(tmp) / "bundle"
            export_proc = subprocess.run(
                [
                    sys.executable,
                    str(PACKAGING_SCRIPT),
                    "--export-bundle",
                    str(dest),
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=SUBPROCESS_TIMEOUT_S,
                cwd=str(PLUGIN_ROOT),
            )
            self.assertEqual(export_proc.returncode, 0, export_proc.stderr or export_proc.stdout)
            bundled_banner = dest / "skills" / "solution-builder" / "references" / "banner.md"
            self.assertTrue(
                bundled_banner.is_file(),
                "A cópia recursiva de skills/ deve incluir references/banner.md no bundle.",
            )
            self._assert_banner_identity(read_utf8(bundled_banner), "bundle/banner.md")
            bundled_skills = sorted(
                entry.name
                for entry in (dest / "skills").iterdir()
                if entry.is_dir() and (entry / "SKILL.md").is_file()
            )
            self.assertEqual(len(bundled_skills), EXPECTED_SKILL_COUNT)
            bundled_agents = sorted((dest / "agents").glob("sdd-*.md"))
            self.assertEqual(len(bundled_agents), EXPECTED_AGENT_COUNT)

        resources_src = read_utf8(OPENCODE_RESOURCES)
        self.assertIn("SKILL.md", resources_src)
        self.assertIn("readdir", resources_src)
        self.assertIn("skills", resources_src)
        self.assertIn("sdd-opencode", resources_src)
        self.assertIn("sdd-${dir}", resources_src)
        skill_dirs = list_skill_dirs()
        self.assertEqual(len(skill_dirs), EXPECTED_SKILL_COUNT)
        self.assertNotIn("banner", skill_dirs)
        self.assertFalse((SKILLS_DIR / "banner" / "SKILL.md").exists())
        implied_resources = len(skill_dirs) + 1
        self.assertEqual(implied_resources, EXPECTED_OPENCODE_RESOURCE_COUNT)
        self.assertEqual(
            len(list((PLUGIN_ROOT / "agents").glob("sdd-*.md"))),
            EXPECTED_AGENT_COUNT,
        )
        build_src = read_utf8(OPENCODE_BUILD)
        self.assertIn("../skills", build_src)
        self.assertIn("dist/assets/skills", build_src)

        if OPENCODE_ASSETS.is_dir():
            asset_banner = (
                OPENCODE_ASSETS / "skills" / "solution-builder" / "references" / "banner.md"
            )
            self.assertTrue(asset_banner.is_file(), "banner.md deve entrar nos assets OpenCode.")
            asset_skills = sorted(
                entry.name
                for entry in (OPENCODE_ASSETS / "skills").iterdir()
                if entry.is_dir() and (entry / "SKILL.md").is_file()
            )
            self.assertEqual(len(asset_skills), EXPECTED_SKILL_COUNT)
            self.assertNotIn("banner", asset_skills)
            adapter = OPENCODE_ASSETS / "adapter.md"
            self.assertTrue(adapter.is_file())
            self.assertEqual(len(asset_skills) + 1, EXPECTED_OPENCODE_RESOURCE_COUNT)
            asset_agents = sorted((OPENCODE_ASSETS / "agents").glob("sdd-*.md"))
            self.assertEqual(len(asset_agents), EXPECTED_AGENT_COUNT)

    def test_full_banner_contract_e2e_chain(self) -> None:
        """TC22: cadeia referência → skills → agentes → README → --check --json."""
        reference = self._assert_banner_identity(read_utf8(BANNER_PATH), "banner.md")
        solution = self._assert_banner_identity(
            read_utf8(SOLUTION_SKILL_PATH),
            "solution-builder/SKILL.md",
        )
        orchestrator = self._assert_banner_identity(
            read_utf8(ORCHESTRATOR_SKILL_PATH),
            "orchestrator-builder/SKILL.md",
        )
        self.assertEqual(reference.splitlines(), solution.splitlines())
        self.assertEqual(reference.splitlines(), orchestrator.splitlines())

        for slug in COORDINATOR_SLUGS:
            for label, body in self._coordinator_bodies(slug):
                self._assert_no_banner_art(body, label)
                self.assertIn("banner", body.lower())
                self.assertIn("banner.md", body)

        readme = read_utf8(README_PATH)
        self.assertIn("banner.md", readme)
        self.assertIn("primeira resposta", readme.lower())
        proc, payload = run_packaging(["--check", "--json"])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(payload.get("status"), "ok")
        self.assertEqual(payload.get("errors"), [])
        self.assertEqual(list_skill_dirs(), sorted(SHARED_SKILLS))
        for skill_name in EXCLUDED_SKILLS:
            self._assert_no_banner_art(
                read_utf8(SKILLS_DIR / skill_name / "SKILL.md"),
                f"{skill_name}/SKILL.md",
            )

    def test_rich_banner_svg_asset_valid_and_exported_in_bundle(self) -> None:
        """Garante que assets/banner.svg é SVG válido, autocontido, exportado e auditado."""
        self.assertTrue(BANNER_SVG_PATH.is_file(), f"Banner SVG ausente: {BANNER_SVG_PATH}")
        raw_svg = read_utf8(BANNER_SVG_PATH)
        root = ET.fromstring(raw_svg)
        self.assertTrue(root.tag.endswith("svg"), f"Raiz XML inesperada: {root.tag}")
        self.assertEqual(root.attrib.get("viewBox"), "0 0 380 80")
        self.assertEqual(root.attrib.get("width"), "380")
        self.assertEqual(root.attrib.get("height"), "80")

        lowered_svg = raw_svg.lower()
        self.assertNotIn("<script", lowered_svg, "SVG não pode conter scripts.")
        self.assertNotIn("http://", lowered_svg.replace("http://www.w3.org/2000/svg", ""))
        self.assertNotIn("https://", lowered_svg)

        # Paleta Retro Arcade alinhada a assets/logo.svg
        for color in ("#FBBF24", "#22D3EE", "#0F172A", "#F8FAFC"):
            self.assertIn(color, raw_svg)
        self.assertIn("ORCHESTRATOR", raw_svg)
        self.assertIn("SPEC-DRIVEN DEVELOPMENT", raw_svg)

        with tempfile.TemporaryDirectory(prefix="sdd-rich-banner-bundle-") as tmp:
            dest = Path(tmp) / "bundle"
            exp_proc, exp_payload = run_packaging(["--export-bundle", str(dest), "--json"])
            self.assertEqual(exp_proc.returncode, 0, exp_proc.stderr)
            self.assertEqual(exp_payload.get("status"), "ok")
            exported_banner = dest / "assets" / "banner.svg"
            self.assertTrue(exported_banner.is_file(), "assets/banner.svg ausente no bundle.")
            self.assertEqual(exported_banner.read_bytes(), BANNER_SVG_PATH.read_bytes())

            # Adultera banner SVG instalado e valida detecção AGY003
            exported_banner.write_text("<svg/>", encoding="utf-8")
            audit_proc, audit_payload = run_packaging(["--check-installed", str(dest), "--json"])
            self.assertEqual(audit_proc.returncode, 1)
            self.assertEqual(audit_payload.get("status"), "error")
            codes = [err.get("code") for err in audit_payload.get("errors", [])]
            self.assertIn("AGY003", codes)

    def test_rich_banner_contract_for_web_hosts_and_fallback(self) -> None:
        """Valida contrato do banner rico (SVG + Markdown puro + fallback) sem alterar TUI."""
        banner_md = read_utf8(BANNER_PATH)
        orch_skill = read_utf8(ORCHESTRATOR_SKILL_PATH)
        sol_skill = read_utf8(SOLUTION_SKILL_PATH)
        readme = read_utf8(README_PATH)

        # TUI preservado intacto e variante rica declarada em banner.md + skills
        for text, label in (
            (banner_md, "banner.md"),
            (orch_skill, "orchestrator-builder/SKILL.md"),
            (sol_skill, "solution-builder/SKILL.md"),
        ):
            self._assert_banner_identity(text, label)
            lowered = text.lower()
            self.assertIn("assets/banner.svg", text, f"{label} deve referenciar assets/banner.svg.")
            self.assertIn(RICH_BANNER_SVG_URL, text, f"{label} deve conter a URL pública do SVG.")
            self.assertIn("markdown puro", lowered, f"{label} deve exigir Markdown puro.")
            self.assertIn("<img>", lowered, f"{label} deve proibir tags HTML <img>.")
            self.assertIn("fallback", lowered, f"{label} deve prever fallback sem imagem.")
            self.assertIn("caminho local", lowered, f"{label} deve prever caminho local em hosts GUI.")
            self.assertIn("nunca", lowered)
            for host in RICH_WEB_HOSTS:
                self.assertIn(host, text, f"{label} deve citar o ambiente rico {host}.")

        self.assertIn("sdd-orchestrator-rich", banner_md)
        self.assertIn("rich-markdown-svg", banner_md)
        self.assertIn("> **SDD · Orchestrator Builder**", banner_md)
        self.assertIn("> **SDD · Solution Builder**", banner_md)
        self.assertIn("> **SDD · Orchestrator Builder**", orch_skill)
        self.assertIn("> **SDD · Solution Builder**", sol_skill)

        # Agentes coordenadores nas 3 árvores instruem o perfil rico sem embutir o desenho TUI
        for slug in COORDINATOR_SLUGS:
            for label, body in self._coordinator_bodies(slug):
                self._assert_no_banner_art(body, label)
                self.assertIn("assets/banner.svg", body, f"{label} deve citar assets/banner.svg.")
                for host in RICH_WEB_HOSTS:
                    self.assertIn(host, body, f"{label} deve citar {host}.")

        # README documenta os dois perfis e o ativo assets/banner.svg
        self.assertIn("assets/banner.svg", readme)
        self.assertIn("sdd-orchestrator-rich", readme)
        for host in RICH_WEB_HOSTS:
            self.assertIn(host, readme, f"README.md deve documentar {host}.")


if __name__ == "__main__":
    unittest.main()
