"""Suíte de testes determinística para empacotamento multi-host e perfis Antigravity do sdd-builder.

Cobre os casos de teste TC01, TC02, TC03, TC04, TC05, TC13 e TC18 da feature F08,
os casos TC13, TC14 e TC16 da feature F09 (7 skills compartilhadas com
orchestrator-builder, preservando os 13 agentes) e os casos TC09, TC10, TC11 e
TC16 da feature F10 (`--check-installed`, exportação atômica via staging e
`--install` composto) utilizando exclusivamente Python 3.9+ stdlib e unittest.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Sequence, Tuple
from unittest import mock

PLUGIN_ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE_ROOT = PLUGIN_ROOT.parent
SCRIPT_PATH = PLUGIN_ROOT / "scripts" / "antigravity_packaging.py"

EXPECTED_AGENT_COUNT = 13
COORDINATOR_SLUGS = frozenset(
    {
        "sdd-builder",
        "sdd-solution-builder",
        "sdd-prd-builder",
        "sdd-spec-builder",
        "sdd-feature-builder",
    }
)
SHARED_SKILLS = (
    "solution-builder",
    "prd-builder",
    "spec-builder",
    "feature-builder",
    "work-unit",
    "progress-tracker",
    "orchestrator-builder",
)
ORCHESTRATOR_BUILDER_REQUIRED_FILES = (
    "skills/orchestrator-builder/SKILL.md",
    "skills/orchestrator-builder/references/dag-scheduler.md",
)
FORBIDDEN_CLAUDE_TOOLS = (
    "Read",
    "Glob",
    "Grep",
    "Write",
    "Edit",
    "Bash",
    "Task",
)
FORBIDDEN_TOOLS_RE = re.compile(
    r"\b(" + "|".join(re.escape(tool) for tool in FORBIDDEN_CLAUDE_TOOLS) + r")\b"
)
TOOLS_KEY_RE = re.compile(r"(?m)^\s*tools\s*:")
FRONTMATTER_SPLIT_RE = re.compile(
    r"\A---(?:\r?\n)(.*?)^---(?:\r?\n|\Z)",
    re.DOTALL | re.MULTILINE,
)
TOP_LEVEL_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:(.*)$")

PLUGIN_MANIFEST_RELPATHS: Dict[str, str] = {
    "codex": ".codex-plugin/plugin.json",
    "claude": ".claude-plugin/plugin.json",
    "cursor": ".cursor-plugin/plugin.json",
    "copilot": ".plugin/plugin.json",
    "antigravity": ".antigravity-plugin/plugin.json",
    "grok": "plugin.json",
}
MARKETPLACE_MANIFEST_EXPECTED_NAMES: Dict[str, str] = {
    "marketplace.json": "markv-ai-plugins",
    ".claude-plugin/marketplace.json": "markv-ai-plugins",
    ".cursor-plugin/marketplace.json": "markv-ai-plugins",
    ".github/plugin/marketplace.json": "arquiteto-movel-plugins",
}
COMMON_PLUGIN_FIELDS = (
    "name",
    "version",
    "description",
    "keywords",
    "author",
    "license",
)


def _read_utf8_exact(path: Path) -> str:
    """Lê arquivo em UTF-8 preservando quebras de linha exatas (byte-a-byte)."""
    return path.read_bytes().decode("utf-8")


def _split_frontmatter(content: str) -> Tuple[str, str]:
    """Separa o frontmatter bruto do corpo Markdown preservando o corpo byte-a-byte."""
    match = FRONTMATTER_SPLIT_RE.match(content)
    if match is None:
        raise AssertionError("Frontmatter YAML ausente ou delimitadores '---' inválidos.")
    return match.group(1), content[match.end() :]


def _parse_scalar(raw_value: str) -> Any:
    value = raw_value.strip()
    if not value:
        return ""
    if value == "true":
        return True
    if value == "false":
        return False
    if value.startswith('"'):
        return json.loads(value)
    if value.startswith("'") and len(value) >= 2 and value.endswith("'"):
        return value[1:-1].replace("''", "'")
    return value


def _fold_block_lines(lines: Sequence[str], style: str) -> str:
    non_empty = [line for line in lines if line.strip() != ""]
    if not non_empty:
        return ""
    min_indent = min(len(line) - len(line.lstrip(" ")) for line in non_empty)
    stripped = [line[min_indent:] if len(line) >= min_indent else "" for line in lines]
    if style.startswith("|"):
        return "\n".join(stripped).rstrip("\n")

    paragraphs: List[str] = []
    parts: List[str] = []
    for line in stripped:
        if line.strip() == "":
            if parts:
                paragraphs.append(" ".join(parts))
                parts = []
        else:
            parts.append(line.strip())
    if parts:
        paragraphs.append(" ".join(parts))
    return "\n".join(paragraphs)


def _parse_frontmatter(content: str) -> Tuple[Dict[str, Any], str, str]:
    """Faz parse independente do frontmatter YAML e retorna (dict, raw_fm, body_exato)."""
    raw_fm, body = _split_frontmatter(content)
    lines = raw_fm.splitlines()
    data: Dict[str, Any] = {}
    idx = 0
    total = len(lines)

    while idx < total:
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue

        match = TOP_LEVEL_KEY_RE.match(line)
        if match is None:
            raise AssertionError(f"Linha inválida no frontmatter: {line!r}")

        key = match.group(1)
        rest = match.group(2).strip()
        idx += 1

        if rest in (">", ">-", ">+", "|", "|-", "|+"):
            block_lines: List[str] = []
            while idx < total:
                next_line = lines[idx]
                if next_line.strip() == "":
                    block_lines.append("")
                    idx += 1
                    continue
                if next_line.startswith(" ") or next_line.startswith("\t"):
                    block_lines.append(next_line.replace("\t", "  "))
                    idx += 1
                    continue
                break
            data[key] = _fold_block_lines(block_lines, rest)
            continue

        if rest == "":
            items: List[Any] = []
            while idx < total:
                next_line = lines[idx]
                if not next_line.strip() or next_line.lstrip().startswith("#"):
                    idx += 1
                    continue
                item_match = re.match(r"^[ \t]+-\s*(.*)$", next_line)
                if item_match is not None:
                    items.append(_parse_scalar(item_match.group(1)))
                    idx += 1
                    continue
                break
            data[key] = items
            continue

        if rest.startswith("["):
            try:
                data[key] = json.loads(rest)
            except json.JSONDecodeError:
                inner = rest[1:-1].strip()
                data[key] = [_parse_scalar(p) for p in inner.split(",")] if inner else []
            continue

        data[key] = _parse_scalar(rest)

    return data, raw_fm, body


def _extract_raw_inline_value(raw_frontmatter: str, field_name: str) -> Optional[str]:
    """Extrai o valor inline bruto de uma chave de topo no frontmatter."""
    for line in raw_frontmatter.splitlines():
        match = TOP_LEVEL_KEY_RE.match(line)
        if match and match.group(1) == field_name:
            return match.group(2).strip()
    return None


def _inject_frontmatter_lines(path: Path, extra_lines: Sequence[str]) -> None:
    """Injeta linhas extras no frontmatter preservando o corpo Markdown byte-a-byte."""
    content = _read_utf8_exact(path)
    raw_fm, body = _split_frontmatter(content)
    prefix = raw_fm if raw_fm.endswith("\n") else raw_fm + "\n"
    injected = "\n".join(extra_lines) + "\n"
    updated = f"---\n{prefix}{injected}---\n{body}"
    path.write_bytes(updated.encode("utf-8"))


def _sha256_dir_files(directory: Path, pattern: str = "sdd-*.md") -> Dict[str, str]:
    """Calcula mapa ordenado {nome_arquivo: sha256_hex} para arquivos correspondentes."""
    hashes: Dict[str, str] = {}
    for file_path in sorted(directory.glob(pattern)):
        hashes[file_path.name] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return hashes


def _snapshot_tree_sha256(root_dir: Path) -> Dict[str, str]:
    """Captura snapshot determinístico {rel_posix: sha256_hex} de todos os arquivos."""
    snapshot: Dict[str, str] = {}
    for file_path in sorted(p for p in root_dir.rglob("*") if p.is_file()):
        rel_posix = file_path.relative_to(root_dir).as_posix()
        snapshot[rel_posix] = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return snapshot


def _find_temp_packaging_artifacts(parent_dir: Path) -> List[Path]:
    """Lista diretórios ou arquivos temporários .staging-* / .backup-* residuais."""
    if not parent_dir.is_dir():
        return []
    return sorted(
        entry
        for entry in parent_dir.iterdir()
        if ".staging-" in entry.name or ".backup-" in entry.name
    )


def _load_packaging_module() -> ModuleType:
    """Carrega scripts/antigravity_packaging.py diretamente do worktree atual."""
    module_name = "_sdd_antigravity_packaging_under_test"
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, str(SCRIPT_PATH))
    if spec is None or spec.loader is None:
        raise AssertionError(f"Não foi possível carregar o módulo em {SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _copy_isolated_fixture(tmp_base: Path) -> Tuple[Path, Path]:
    """Cria cópia isolada rápida de plugin_root e marketplace_root sem node_modules/.git."""
    marketplace_root = tmp_base / "marketplace"
    plugin_root = marketplace_root / "sdd-builder"
    plugin_root.mkdir(parents=True, exist_ok=True)

    # 1. Os 4 manifests do marketplace
    for rel_path in MARKETPLACE_MANIFEST_EXPECTED_NAMES:
        src = MARKETPLACE_ROOT / rel_path
        dst = marketplace_root / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 2. Os manifests do plugin
    for rel_path in PLUGIN_MANIFEST_RELPATHS.values():
        src = PLUGIN_ROOT / rel_path
        dst = plugin_root / rel_path
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)

    # 3. opencode/package.json e README.md (sem copiar opencode/node_modules)
    opencode_dst = plugin_root / "opencode" / "package.json"
    opencode_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(PLUGIN_ROOT / "opencode" / "package.json", opencode_dst)
    shutil.copy2(PLUGIN_ROOT / "README.md", plugin_root / "README.md")

    # 4. Diretórios de agentes, assets e skills compartilhadas
    ignore_junk = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store")
    for folder_name in ("agents", "copilot-agents", "antigravity-agents", "skills"):
        shutil.copytree(
            PLUGIN_ROOT / folder_name,
            plugin_root / folder_name,
            ignore=ignore_junk,
        )
    if (PLUGIN_ROOT / "assets").is_dir():
        shutil.copytree(
            PLUGIN_ROOT / "assets",
            plugin_root / "assets",
            ignore=ignore_junk,
        )

    return plugin_root, marketplace_root


def _run_packaging_cli(
    args: Sequence[str],
) -> Tuple[subprocess.CompletedProcess[str], Dict[str, Any]]:
    """Executa scripts/antigravity_packaging.py via subprocess e faz parse do JSON."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        payload = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(
            f"Saída stdout não é JSON válido (rc={proc.returncode}):\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        ) from exc
    return proc, payload


class TestAntigravityPackaging(unittest.TestCase):
    """Testes automatizados de empacotamento, paridade e CLI Antigravity (F08/F09/F10)."""

    def _assert_exported_skills_complete(
        self,
        bundle_dir: Path,
        source_plugin_root: Path,
    ) -> None:
        """Valida presença e integridade byte-a-byte das 7 skills compartilhadas no bundle."""
        exported_skills_dir = bundle_dir / "skills"
        self.assertTrue(exported_skills_dir.is_dir())
        self.assertEqual(len(SHARED_SKILLS), 7)

        exported_skill_dirs = sorted(
            entry.name
            for entry in exported_skills_dir.iterdir()
            if entry.is_dir() and (entry / "SKILL.md").is_file()
        )
        self.assertEqual(
            exported_skill_dirs,
            sorted(SHARED_SKILLS),
            (
                "Conjunto de skills exportadas diverge das 7 skills esperadas: "
                f"{exported_skill_dirs}"
            ),
        )

        for skill_name in SHARED_SKILLS:
            exported_skill_md = exported_skills_dir / skill_name / "SKILL.md"
            source_skill_md = source_plugin_root / "skills" / skill_name / "SKILL.md"
            self.assertTrue(
                exported_skill_md.is_file(),
                f"Skill '{skill_name}' ausente no bundle exportado",
            )
            self.assertTrue(
                source_skill_md.is_file(),
                f"Skill de origem '{skill_name}' ausente em {source_plugin_root}",
            )
            self.assertEqual(
                exported_skill_md.read_bytes(),
                source_skill_md.read_bytes(),
            )

        for rel_path in ORCHESTRATOR_BUILDER_REQUIRED_FILES:
            exported_file = bundle_dir / rel_path
            source_file = source_plugin_root / rel_path
            self.assertTrue(
                exported_file.is_file(),
                f"Artefato obrigatório '{rel_path}' ausente no bundle exportado",
            )
            self.assertTrue(
                source_file.is_file(),
                f"Artefato de origem '{rel_path}' ausente em {source_plugin_root}",
            )
            self.assertEqual(
                exported_file.read_bytes(),
                source_file.read_bytes(),
                f"Conteúdo de '{rel_path}' diverge da origem no bundle exportado",
            )

    def _assert_valid_antigravity_agent_frontmatter(
        self,
        agent_path: Path,
        canonical_fm: Dict[str, Any],
    ) -> str:
        """Valida regras de frontmatter Antigravity e retorna o corpo Markdown exato."""
        slug = agent_path.stem
        content = _read_utf8_exact(agent_path)
        agy_fm, raw_fm, agy_body = _parse_frontmatter(content)

        self.assertEqual(agy_fm.get("name"), slug, f"name inválido em {agent_path}")
        self.assertIsInstance(agy_fm.get("description"), str)
        self.assertTrue(
            str(agy_fm.get("description", "")).strip(),
            f"description vazia em {agent_path}",
        )
        self.assertEqual(agy_fm.get("model"), "inherit", f"model inválido em {agent_path}")
        self.assertIs(agy_fm.get("subagent"), True, f"subagent != true em {agent_path}")

        skills = agy_fm.get("skills")
        self.assertIsInstance(skills, list, f"skills não é lista em {agent_path}")
        self.assertTrue(skills, f"skills vazia em {agent_path}")
        self.assertTrue(
            all(isinstance(item, str) and item.strip() for item in skills),
            f"skills contém item inválido em {agent_path}",
        )
        self.assertEqual(
            skills,
            canonical_fm.get("skills"),
            f"skills de {agent_path.name} diverge de agents/{agent_path.name}",
        )

        if slug in COORDINATOR_SLUGS:
            self.assertIs(
                agy_fm.get("mainAgent"),
                True,
                f"Coordenador {slug} deve declarar mainAgent: true",
            )
        else:
            self.assertNotIn(
                "mainAgent",
                agy_fm,
                f"Especialista {slug} não deve declarar mainAgent",
            )

        self.assertNotIn("tools", agy_fm, f"Chave tools presente em {agent_path}")
        self.assertIsNone(
            TOOLS_KEY_RE.search(raw_fm),
            f"Linha 'tools:' encontrada no frontmatter bruto de {agent_path}",
        )
        forbidden_hits = FORBIDDEN_TOOLS_RE.findall(raw_fm)
        self.assertEqual(
            forbidden_hits,
            [],
            f"Ferramentas Claude Code proibidas em {agent_path}: {forbidden_hits}",
        )
        return agy_body

    # TC01 — AC1 (F08) e TC14 (F09: preserva exatamente 13 agentes, sem 14º agente)
    def test_antigravity_agents_have_no_claude_tools(self) -> None:
        canonical_files = sorted((PLUGIN_ROOT / "agents").glob("sdd-*.md"))
        antigravity_files = sorted((PLUGIN_ROOT / "antigravity-agents").glob("sdd-*.md"))

        self.assertEqual(len(canonical_files), EXPECTED_AGENT_COUNT)
        self.assertEqual(len(antigravity_files), EXPECTED_AGENT_COUNT)
        self.assertEqual(
            [p.name for p in antigravity_files],
            [p.name for p in canonical_files],
        )
        canonical_slugs = {p.stem for p in canonical_files}
        self.assertNotIn("sdd-orchestrator-builder", canonical_slugs)
        self.assertNotIn("orchestrator-builder", canonical_slugs)

        coordinators_seen = 0
        specialists_seen = 0
        for canonical_path, agy_path in zip(canonical_files, antigravity_files):
            with self.subTest(agent=agy_path.name):
                canonical_fm, _, _ = _parse_frontmatter(_read_utf8_exact(canonical_path))
                self._assert_valid_antigravity_agent_frontmatter(agy_path, canonical_fm)
                if agy_path.stem in COORDINATOR_SLUGS:
                    coordinators_seen += 1
                else:
                    specialists_seen += 1

        self.assertEqual(coordinators_seen, 5)
        self.assertEqual(specialists_seen, 8)

    # TC02 — AC1
    def test_validator_rejects_forbidden_claude_tool_in_antigravity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
            target_agent = plugin_root / "antigravity-agents" / "sdd-builder.md"
            _inject_frontmatter_lines(target_agent, ["tools: [Read, Bash]"])

            proc, report = _run_packaging_cli(
                [
                    "--check",
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                    "--marketplace-root",
                    str(marketplace_root),
                ]
            )

            self.assertEqual(proc.returncode, 1)
            self.assertEqual(report.get("status"), "error")
            checked = report.get("checked", {})
            self.assertGreaterEqual(checked.get("forbidden_antigravity_tools_found", 0), 1)

            agy001_errors = [
                err for err in report.get("errors", []) if err.get("code") == "AGY001"
            ]
            self.assertTrue(
                agy001_errors,
                f"Esperado erro AGY001, obtido: {report.get('errors')}",
            )
            matching = [
                err
                for err in agy001_errors
                if "antigravity-agents/sdd-builder.md" in err.get("file", "")
                and "Read" in err.get("message", "")
                and "Bash" in err.get("message", "")
            ]
            self.assertTrue(
                matching,
                f"Erro AGY001 não citou arquivo infrator e ferramentas proibidas: {agy001_errors}",
            )

    # TC03 — AC1 (F08) e TC14 (F09: paridade byte-a-byte preservando 13 agentes)
    def test_agent_body_parity_and_drift_detection(self) -> None:
        claude_map = {
            p.stem: p for p in sorted((PLUGIN_ROOT / "agents").glob("sdd-*.md"))
        }
        copilot_map = {
            p.name[: -len(".agent.md")]: p
            for p in sorted((PLUGIN_ROOT / "copilot-agents").glob("sdd-*.agent.md"))
        }
        antigravity_map = {
            p.stem: p
            for p in sorted((PLUGIN_ROOT / "antigravity-agents").glob("sdd-*.md"))
        }

        self.assertEqual(len(claude_map), EXPECTED_AGENT_COUNT)
        self.assertEqual(set(copilot_map.keys()), set(claude_map.keys()))
        self.assertEqual(set(antigravity_map.keys()), set(claude_map.keys()))

        for slug in sorted(claude_map.keys()):
            with self.subTest(parity_agent=slug):
                _, claude_body = _split_frontmatter(_read_utf8_exact(claude_map[slug]))
                _, copilot_body = _split_frontmatter(_read_utf8_exact(copilot_map[slug]))
                _, agy_body = _split_frontmatter(_read_utf8_exact(antigravity_map[slug]))

                self.assertEqual(
                    copilot_body.encode("utf-8"),
                    claude_body.encode("utf-8"),
                    f"Corpo de copilot-agents/{slug}.agent.md diverge de agents/{slug}.md",
                )
                self.assertEqual(
                    agy_body.encode("utf-8"),
                    claude_body.encode("utf-8"),
                    f"Corpo de antigravity-agents/{slug}.md diverge de agents/{slug}.md",
                )

        # Drift de corpo (1 linha alterada em espelho) -> PKG005
        for rel_target in (
            "antigravity-agents/sdd-builder.md",
            "copilot-agents/sdd-builder.agent.md",
        ):
            with self.subTest(body_drift=rel_target):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    mirror_file = plugin_root / rel_target
                    mirror_file.write_bytes(
                        mirror_file.read_bytes() + b"\nLinha de drift artificial.\n"
                    )

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG005", codes)
                    self.assertTrue(
                        any(
                            err.get("code") == "PKG005" and err.get("file") == rel_target
                            for err in report.get("errors", [])
                        ),
                        f"Esperado PKG005 para {rel_target}, obtido: {report.get('errors')}",
                    )

        # Drift de contagem (12 agentes em um diretório) -> PKG004
        for rel_dir, glob_pattern in (
            ("antigravity-agents", "sdd-*.md"),
            ("copilot-agents", "sdd-*.agent.md"),
        ):
            with self.subTest(count_drift=rel_dir):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    agent_files = sorted((plugin_root / rel_dir).glob(glob_pattern))
                    agent_files[-1].unlink()

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG004", codes)

    # TC04 — AC2
    def test_manifests_metadata_sync_and_drift_detection(self) -> None:
        plugin_manifests: Dict[str, Dict[str, Any]] = {}
        for host, rel_path in PLUGIN_MANIFEST_RELPATHS.items():
            raw = (PLUGIN_ROOT / rel_path).read_text(encoding="utf-8")
            parsed = json.loads(raw)
            self.assertIsInstance(parsed, dict, f"{rel_path} deve ser objeto JSON")
            plugin_manifests[host] = parsed

        ref_manifest = plugin_manifests["claude"]
        for field in COMMON_PLUGIN_FIELDS:
            self.assertIn(field, ref_manifest, f"Campo '{field}' ausente no manifesto base")

        for host, data in plugin_manifests.items():
            for field in COMMON_PLUGIN_FIELDS:
                self.assertEqual(
                    data.get(field),
                    ref_manifest.get(field),
                    f"Campo '{field}' diverge entre {host} e claude",
                )

        # Verifica sincronização de repository entre Claude e Antigravity
        self.assertEqual(
            plugin_manifests["antigravity"].get("repository"),
            ref_manifest.get("repository"),
        )

        # Os 4 manifests do marketplace
        expected_source: Optional[str] = None
        expected_category: Optional[str] = None
        for rel_path, expected_mkt_name in MARKETPLACE_MANIFEST_EXPECTED_NAMES.items():
            mkt_data = json.loads((MARKETPLACE_ROOT / rel_path).read_text(encoding="utf-8"))
            self.assertIsInstance(mkt_data, dict)
            self.assertEqual(
                mkt_data.get("name"),
                expected_mkt_name,
                f"Nome do marketplace incorreto em {rel_path}",
            )

            plugins = mkt_data.get("plugins")
            self.assertIsInstance(plugins, list)
            entries = [
                entry
                for entry in plugins
                if isinstance(entry, dict) and entry.get("name") == ref_manifest["name"]
            ]
            self.assertEqual(
                len(entries),
                1,
                f"Esperada 1 entrada para {ref_manifest['name']} em {rel_path}",
            )
            entry = entries[0]
            for field in ("name", "version", "description", "keywords"):
                self.assertEqual(
                    entry.get(field),
                    ref_manifest.get(field),
                    f"Campo '{field}' diverge em {rel_path}",
                )

            if expected_source is None:
                expected_source = entry.get("source")
                expected_category = entry.get("category")
            else:
                self.assertEqual(entry.get("source"), expected_source)
                self.assertEqual(entry.get("category"), expected_category)

        # opencode/package.json
        opencode_pkg = json.loads(
            (PLUGIN_ROOT / "opencode" / "package.json").read_text(encoding="utf-8")
        )
        self.assertIsInstance(opencode_pkg, dict)
        self.assertEqual(opencode_pkg.get("version"), ref_manifest.get("version"))
        self.assertEqual(opencode_pkg.get("license"), ref_manifest.get("license"))

        # Fixture negativa: versão divergente em manifest -> PKG002
        for scenario in ("antigravity_plugin", "marketplace_root", "opencode_package"):
            with self.subTest(version_drift=scenario):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    if scenario == "antigravity_plugin":
                        target = plugin_root / ".antigravity-plugin" / "plugin.json"
                        payload = json.loads(target.read_text(encoding="utf-8"))
                        payload["version"] = f"{payload['version']}-drift"
                        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
                    elif scenario == "marketplace_root":
                        target = marketplace_root / "marketplace.json"
                        payload = json.loads(target.read_text(encoding="utf-8"))
                        for entry in payload["plugins"]:
                            if entry.get("name") == ref_manifest["name"]:
                                entry["version"] = f"{entry['version']}-drift"
                        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
                    else:
                        target = plugin_root / "opencode" / "package.json"
                        payload = json.loads(target.read_text(encoding="utf-8"))
                        payload["version"] = f"{payload['version']}-drift"
                        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG002", codes)

        # Fixture negativa: JSON malformado -> PKG001
        for rel_target, is_marketplace in (
            (".cursor-plugin/plugin.json", False),
            (".github/plugin/marketplace.json", True),
        ):
            with self.subTest(malformed_json=rel_target):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    base = marketplace_root if is_marketplace else plugin_root
                    (base / rel_target).write_text("{ invalid json", encoding="utf-8")

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG001", codes)

    # TC05 — AC2
    def test_host_specific_manifest_and_frontmatter_rules(self) -> None:
        codex = json.loads(
            (PLUGIN_ROOT / PLUGIN_MANIFEST_RELPATHS["codex"]).read_text(encoding="utf-8")
        )
        self.assertEqual(codex["skills"], "./skills/")
        for field in ("logo", "composerIcon"):
            path = codex["interface"][field]
            self.assertEqual(path, "./assets/logo.svg")
            self.assertTrue((PLUGIN_ROOT / path).is_file())

        # Regras de manifests no repositório real
        for host in ("claude", "cursor", "antigravity"):
            rel_path = PLUGIN_MANIFEST_RELPATHS[host]
            data = json.loads((PLUGIN_ROOT / rel_path).read_text(encoding="utf-8"))
            self.assertNotIn("agents", data, f"{rel_path} não deve declarar 'agents'")
            self.assertNotIn("skills", data, f"{rel_path} não deve declarar 'skills'")

        agy_manifest = json.loads(
            (PLUGIN_ROOT / ".antigravity-plugin" / "plugin.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertIsInstance(agy_manifest.get("displayName"), str)
        self.assertTrue(agy_manifest["displayName"].strip())

        copilot_manifest = json.loads(
            (PLUGIN_ROOT / ".plugin" / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(copilot_manifest.get("agents"), "copilot-agents/")
        self.assertEqual(copilot_manifest.get("skills"), ["skills/"])

        grok_manifest = json.loads(
            (PLUGIN_ROOT / "plugin.json").read_text(encoding="utf-8")
        )
        self.assertEqual(grok_manifest.get("agents"), "agents/")
        self.assertEqual(grok_manifest.get("skills"), ["skills/"])
        self.assertEqual(grok_manifest.get("logo"), "assets/logo.svg")
        self.assertTrue((PLUGIN_ROOT / "assets" / "logo.svg").is_file())

        # Regras de frontmatter em agents/*.md
        claude_files = sorted((PLUGIN_ROOT / "agents").glob("sdd-*.md"))
        self.assertEqual(len(claude_files), EXPECTED_AGENT_COUNT)
        for path in claude_files:
            with self.subTest(claude_agent=path.name):
                fm, _, _ = _parse_frontmatter(_read_utf8_exact(path))
                self.assertEqual(fm.get("model"), "inherit")
                self.assertIsInstance(fm.get("tools"), list)
                self.assertTrue(fm["tools"])
                self.assertIsInstance(fm.get("skills"), list)
                self.assertTrue(fm["skills"])

        # Regras de frontmatter em copilot-agents/*.agent.md
        copilot_files = sorted((PLUGIN_ROOT / "copilot-agents").glob("sdd-*.agent.md"))
        self.assertEqual(len(copilot_files), EXPECTED_AGENT_COUNT)
        for path in copilot_files:
            with self.subTest(copilot_agent=path.name):
                fm, raw_fm, _ = _parse_frontmatter(_read_utf8_exact(path))
                self.assertNotIn("model", fm)
                self.assertNotIn("skills", fm)
                raw_tools = _extract_raw_inline_value(raw_fm, "tools")
                self.assertIsNotNone(raw_tools, f"Campo 'tools' ausente em {path.name}")
                parsed_tools = json.loads(raw_tools or "")
                self.assertIsInstance(parsed_tools, list)
                self.assertTrue(parsed_tools)
                self.assertTrue(
                    all(
                        isinstance(tool, str) and tool.strip() != "" and tool == tool.lower()
                        for tool in parsed_tools
                    ),
                    f"tools Copilot deve conter apenas strings minúsculas em {path.name}",
                )

        # Fixtures negativas: violações de manifesto específico de host -> PKG003
        for rel_manifest, forbidden_key, value in (
            (".claude-plugin/plugin.json", "agents", "./agents/"),
            (".antigravity-plugin/plugin.json", "skills", ["skills/"]),
        ):
            with self.subTest(manifest_violation=f"{rel_manifest}:{forbidden_key}"):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    target = plugin_root / rel_manifest
                    data = json.loads(target.read_text(encoding="utf-8"))
                    data[forbidden_key] = value
                    target.write_text(json.dumps(data, indent=2), encoding="utf-8")

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG003", codes)

        # Fixtures negativas: violações de frontmatter Copilot -> PKG006
        for label, extra_lines in (
            ("copilot_model", ["model: inherit"]),
            ("copilot_skills", ["skills:", "  - sdd-builder-plugin:prd-builder"]),
        ):
            with self.subTest(frontmatter_violation=label):
                with tempfile.TemporaryDirectory() as tmp:
                    plugin_root, marketplace_root = _copy_isolated_fixture(Path(tmp))
                    target = plugin_root / "copilot-agents" / "sdd-builder.agent.md"
                    _inject_frontmatter_lines(target, extra_lines)

                    proc, report = _run_packaging_cli(
                        [
                            "--check",
                            "--json",
                            "--plugin-root",
                            str(plugin_root),
                            "--marketplace-root",
                            str(marketplace_root),
                        ]
                    )

                    self.assertEqual(proc.returncode, 1)
                    self.assertEqual(report.get("status"), "error")
                    codes = [err.get("code") for err in report.get("errors", [])]
                    self.assertIn("PKG006", codes)

    # TC13 — AC1 e Integração F01/F03/F04->F08 e F09 (TC13/TC14: 7 skills + 13 agentes)
    def test_sync_agents_and_export_bundle_integration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            bundle_dir = Path(tmp) / "antigravity-bundle"
            proc, result = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(bundle_dir),
                    "--json",
                    "--plugin-root",
                    str(PLUGIN_ROOT),
                ]
            )

            self.assertEqual(proc.returncode, 0)
            self.assertEqual(result.get("status"), "ok")
            self.assertEqual(result.get("action"), "export-bundle")
            self.assertEqual(result.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(result.get("forbidden_antigravity_tools_found"), 0)

            # Manifesto exportado idêntico a .antigravity-plugin/plugin.json
            expected_manifest_path = PLUGIN_ROOT / ".antigravity-plugin" / "plugin.json"
            exported_manifest_path = bundle_dir / "plugin.json"
            self.assertTrue(exported_manifest_path.is_file())
            self.assertEqual(
                exported_manifest_path.read_bytes(),
                expected_manifest_path.read_bytes(),
            )
            exported_manifest = json.loads(exported_manifest_path.read_text(encoding="utf-8"))
            self.assertNotIn("agents", exported_manifest)
            self.assertNotIn("skills", exported_manifest)

            # Exatamente 13 agentes sdd-*.md sem ferramentas Claude Code e corpos idênticos
            canonical_files = sorted((PLUGIN_ROOT / "agents").glob("sdd-*.md"))
            exported_agent_files = sorted((bundle_dir / "agents").glob("sdd-*.md"))
            self.assertEqual(len(exported_agent_files), EXPECTED_AGENT_COUNT)
            self.assertEqual(
                [p.name for p in exported_agent_files],
                [p.name for p in canonical_files],
            )

            for canonical_path, exported_path in zip(canonical_files, exported_agent_files):
                with self.subTest(exported_agent=exported_path.name):
                    canonical_fm, _, canonical_body = _parse_frontmatter(
                        _read_utf8_exact(canonical_path)
                    )
                    exported_body = self._assert_valid_antigravity_agent_frontmatter(
                        exported_path, canonical_fm
                    )
                    self.assertEqual(
                        exported_body.encode("utf-8"),
                        canonical_body.encode("utf-8"),
                    )

            # Todas as 7 skills compartilhadas presentes (incluindo orchestrator-builder e dag-scheduler.md)
            self._assert_exported_skills_complete(bundle_dir, PLUGIN_ROOT)

            # README.md presente e preservado
            exported_readme = bundle_dir / "README.md"
            self.assertTrue(exported_readme.is_file())
            self.assertEqual(
                exported_readme.read_bytes(),
                (PLUGIN_ROOT / "README.md").read_bytes(),
            )

    # TC18 (F08) / TC16 (F09) — AC1 e Integração CLI end-to-end com 7 skills e 13 agentes
    def test_cli_packaging_end_to_end_and_idempotency(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plugin_root, marketplace_root = _copy_isolated_fixture(tmp_path)

            # (1) --sync-agents duas vezes consecutivas -> idempotência via SHA-256
            proc1, res1 = _run_packaging_cli(
                ["--sync-agents", "--json", "--plugin-root", str(plugin_root)]
            )
            self.assertEqual(proc1.returncode, 0)
            self.assertEqual(res1.get("status"), "ok")
            self.assertEqual(res1.get("agents_synced"), EXPECTED_AGENT_COUNT)
            hashes_first = _sha256_dir_files(plugin_root / "antigravity-agents")
            self.assertEqual(len(hashes_first), EXPECTED_AGENT_COUNT)

            proc2, res2 = _run_packaging_cli(
                ["--sync-agents", "--json", "--plugin-root", str(plugin_root)]
            )
            self.assertEqual(proc2.returncode, 0)
            self.assertEqual(res2.get("status"), "ok")
            self.assertEqual(res2.get("agents_synced"), EXPECTED_AGENT_COUNT)
            hashes_second = _sha256_dir_files(plugin_root / "antigravity-agents")
            self.assertEqual(hashes_first, hashes_second)

            # (2) --check --json -> exit 0, contagens exatas e 0 ferramentas proibidas
            check_proc, check_report = _run_packaging_cli(
                [
                    "--check",
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                    "--marketplace-root",
                    str(marketplace_root),
                ]
            )
            self.assertEqual(check_proc.returncode, 0)
            self.assertEqual(check_report.get("status"), "ok")
            self.assertEqual(check_report.get("errors"), [])
            checked = check_report.get("checked", {})
            self.assertEqual(checked.get("plugin_manifests"), 5)
            self.assertEqual(checked.get("marketplace_manifests"), 4)
            self.assertIs(checked.get("opencode_package"), True)
            self.assertEqual(checked.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(checked.get("forbidden_antigravity_tools_found"), 0)

            # (3) --export-bundle <dest> -> exit 0 e bundle válido
            dest_dir = tmp_path / "exported-bundle"
            exp_proc, exp_res = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(exp_proc.returncode, 0)
            self.assertEqual(exp_res.get("status"), "ok")
            self.assertEqual(exp_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(exp_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertTrue((dest_dir / "plugin.json").is_file())
            self.assertEqual(
                len(list((dest_dir / "agents").glob("sdd-*.md"))),
                EXPECTED_AGENT_COUNT,
            )
            self._assert_exported_skills_complete(dest_dir, plugin_root)

            # (4) Reexecução SEM --force -> exit 2 e AGY002 protegendo destino existente
            sentinel = dest_dir / "sentinel.txt"
            sentinel.write_text("proteger", encoding="utf-8")
            dup_proc, dup_res = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(dup_proc.returncode, 2)
            self.assertEqual(dup_res.get("status"), "error")
            dup_codes = [err.get("code") for err in dup_res.get("errors", [])]
            self.assertIn("AGY002", dup_codes)
            self.assertTrue(
                sentinel.is_file(),
                "Destino existente não deveria ter sido modificado sem --force",
            )

            # (5) Reexecução COM --force -> exit 0, bundle atualizado e sem ferramentas Claude Code
            force_proc, force_res = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(dest_dir),
                    "--force",
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(force_proc.returncode, 0)
            self.assertEqual(force_res.get("status"), "ok")
            self.assertEqual(force_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(force_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertFalse(
                sentinel.exists(),
                "Bundle sobrescrito com --force não deveria reter arquivos obsoletos",
            )

            canonical_map = {
                p.stem: p for p in sorted((plugin_root / "agents").glob("sdd-*.md"))
            }
            exported_agents = sorted((dest_dir / "agents").glob("sdd-*.md"))
            self.assertEqual(len(exported_agents), EXPECTED_AGENT_COUNT)
            for exported_path in exported_agents:
                canonical_fm, _, _ = _parse_frontmatter(
                    _read_utf8_exact(canonical_map[exported_path.stem])
                )
                self._assert_valid_antigravity_agent_frontmatter(
                    exported_path, canonical_fm
                )
            self._assert_exported_skills_complete(dest_dir, plugin_root)

    # TC09 (F10) — AC6: auditoria --check-installed (sucesso, drift, tool proibida, destino ausente e flags inválidas)
    def test_check_installed_validates_integrity_and_detects_drift(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plugin_root, _ = _copy_isolated_fixture(tmp_path)
            dest_dir = tmp_path / "installed-antigravity"

            # (1) Exportar bundle e validar --check-installed -> exit 0 e integridade total
            exp_proc, exp_res = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(exp_proc.returncode, 0)
            self.assertEqual(exp_res.get("status"), "ok")

            ok_proc, ok_report = _run_packaging_cli(
                [
                    "--check-installed",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(ok_proc.returncode, 0)
            self.assertEqual(ok_report.get("status"), "ok")
            self.assertEqual(ok_report.get("action"), "check-installed")
            self.assertEqual(ok_report.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(ok_report.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(ok_report.get("mismatched_files"), 0)
            self.assertEqual(ok_report.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(ok_report.get("errors"), [])
            ok_checked = ok_report.get("checked", {})
            self.assertIs(ok_checked.get("manifest_match"), True)
            self.assertIs(ok_checked.get("readme_match"), True)
            self.assertEqual(ok_checked.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(ok_checked.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(ok_checked.get("mismatched_files"), 0)
            self.assertEqual(ok_checked.get("forbidden_antigravity_tools_found"), 0)

            # (2a) Drift de versão/conteúdo em plugin.json instalado -> exit 1 e AGY003
            installed_manifest = dest_dir / "plugin.json"
            original_manifest_bytes = installed_manifest.read_bytes()
            try:
                manifest_payload = json.loads(
                    original_manifest_bytes.decode("utf-8")
                )
                manifest_payload["version"] = f"{manifest_payload['version']}-drift"
                installed_manifest.write_text(
                    json.dumps(manifest_payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )

                manifest_proc, manifest_report = _run_packaging_cli(
                    [
                        "--check-installed",
                        str(dest_dir),
                        "--json",
                        "--plugin-root",
                        str(plugin_root),
                    ]
                )
                self.assertEqual(manifest_proc.returncode, 1)
                self.assertEqual(manifest_report.get("status"), "error")
                self.assertGreaterEqual(manifest_report.get("mismatched_files", 0), 1)
                self.assertIs(
                    manifest_report.get("checked", {}).get("manifest_match"), False
                )
                self.assertTrue(
                    any(
                        err.get("code") == "AGY003"
                        and err.get("file") == "plugin.json"
                        for err in manifest_report.get("errors", [])
                    ),
                    f"Esperado AGY003 em plugin.json, obtido: {manifest_report.get('errors')}",
                )
            finally:
                installed_manifest.write_bytes(original_manifest_bytes)

            # (2b) Drift de conteúdo em uma skill instalada -> exit 1 e AGY003
            installed_skill = dest_dir / "skills" / "feature-builder" / "SKILL.md"
            self.assertTrue(installed_skill.is_file())
            original_skill_bytes = installed_skill.read_bytes()
            try:
                installed_skill.write_bytes(
                    original_skill_bytes + b"\n<!-- drift artificial TC09 -->\n"
                )

                skill_proc, skill_report = _run_packaging_cli(
                    [
                        "--check-installed",
                        str(dest_dir),
                        "--json",
                        "--plugin-root",
                        str(plugin_root),
                    ]
                )
                self.assertEqual(skill_proc.returncode, 1)
                self.assertEqual(skill_report.get("status"), "error")
                self.assertGreaterEqual(skill_report.get("mismatched_files", 0), 1)
                self.assertTrue(
                    any(
                        err.get("code") == "AGY003"
                        and err.get("file") == "skills/feature-builder/SKILL.md"
                        for err in skill_report.get("errors", [])
                    ),
                    f"Esperado AGY003 na skill divergente, obtido: {skill_report.get('errors')}",
                )
            finally:
                installed_skill.write_bytes(original_skill_bytes)

            # (3) Injeção de tools: [Read] em agente instalado -> exit 1 e AGY001
            installed_agent = dest_dir / "agents" / "sdd-builder.md"
            original_agent_bytes = installed_agent.read_bytes()
            try:
                _inject_frontmatter_lines(installed_agent, ["tools: [Read]"])

                tool_proc, tool_report = _run_packaging_cli(
                    [
                        "--check-installed",
                        str(dest_dir),
                        "--json",
                        "--plugin-root",
                        str(plugin_root),
                    ]
                )
                self.assertEqual(tool_proc.returncode, 1)
                self.assertEqual(tool_report.get("status"), "error")
                self.assertGreaterEqual(
                    tool_report.get("forbidden_antigravity_tools_found", 0), 1
                )
                self.assertTrue(
                    any(
                        err.get("code") == "AGY001"
                        and err.get("file") == "agents/sdd-builder.md"
                        and "Read" in err.get("message", "")
                        for err in tool_report.get("errors", [])
                    ),
                    f"Esperado AGY001 em agents/sdd-builder.md, obtido: {tool_report.get('errors')}",
                )
            finally:
                installed_agent.write_bytes(original_agent_bytes)

            # (4) Diretório inexistente -> exit 2 e AGY002
            missing_dir = tmp_path / "diretorio-inexistente"
            missing_proc, missing_report = _run_packaging_cli(
                [
                    "--check-installed",
                    str(missing_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(missing_proc.returncode, 2)
            self.assertEqual(missing_report.get("status"), "error")
            missing_codes = [
                err.get("code") for err in missing_report.get("errors", [])
            ]
            self.assertIn("AGY002", missing_codes)

            # (5) Exclusividade mútua inválida de flags CLI -> exit 2 e AGY002
            for invalid_args in (
                [
                    "--check",
                    "--check-installed",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ],
                [
                    "--install",
                    str(dest_dir),
                    "--export-bundle",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ],
            ):
                with self.subTest(invalid_cli_flags=invalid_args[:2]):
                    inv_proc, inv_report = _run_packaging_cli(invalid_args)
                    self.assertEqual(inv_proc.returncode, 2)
                    self.assertEqual(inv_report.get("status"), "error")
                    inv_codes = [
                        err.get("code") for err in inv_report.get("errors", [])
                    ]
                    self.assertIn("AGY002", inv_codes)

    # TC10 (F10) — AC6: atomicidade de --export-bundle --force e preservação do destino em falha
    def test_export_bundle_force_is_atomic_and_preserves_existing_on_failure(
        self,
    ) -> None:
        packaging = _load_packaging_module()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plugin_root, _ = _copy_isolated_fixture(tmp_path)
            dest_dir = tmp_path / "existing-antigravity-bundle"
            dest_dir.mkdir(parents=True, exist_ok=True)

            marker_path = dest_dir / "marker.txt"
            marker_bytes = b"bundle-anterior-intacto-TC10\n"
            marker_path.write_bytes(marker_bytes)

            existing_plugin_json = dest_dir / "plugin.json"
            existing_plugin_json_bytes = (
                json.dumps(
                    {
                        "name": "sdd-builder-plugin",
                        "version": "0.0.1-previous",
                        "marker": "keep-existing",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            ).encode("utf-8")
            existing_plugin_json.write_bytes(existing_plugin_json_bytes)
            expected_plugin_json_sha = hashlib.sha256(
                existing_plugin_json_bytes
            ).hexdigest()
            initial_dest_snapshot = _snapshot_tree_sha256(dest_dir)

            # (1) Falha simulada em _validate_staged_bundle levantando PackagingError("AGY003", ...)
            with mock.patch.object(
                packaging,
                "_validate_staged_bundle",
                side_effect=packaging.PackagingError(
                    "AGY003",
                    "Falha simulada na pós-validação do staging",
                    file="plugin.json",
                    exit_code=1,
                ),
            ):
                with self.assertRaises(packaging.PackagingError) as exc_ctx:
                    packaging.export_bundle(plugin_root, dest_dir, force=True)

            self.assertEqual(exc_ctx.exception.code, "AGY003")
            self.assertEqual(exc_ctx.exception.exit_code, 1)
            self.assertTrue(marker_path.is_file())
            self.assertEqual(marker_path.read_bytes(), marker_bytes)
            self.assertTrue(existing_plugin_json.is_file())
            self.assertEqual(
                existing_plugin_json.read_bytes(), existing_plugin_json_bytes
            )
            self.assertEqual(
                hashlib.sha256(existing_plugin_json.read_bytes()).hexdigest(),
                expected_plugin_json_sha,
            )
            self.assertEqual(_snapshot_tree_sha256(dest_dir), initial_dest_snapshot)
            self.assertEqual(
                _find_temp_packaging_artifacts(dest_dir.parent),
                [],
                "Diretórios temporários de staging/backup não deveriam restar após falha",
            )

            # (2) Fonte com ferramenta proibida detectada antes da troca -> preserva dest_dir sem resíduos
            source_agent = plugin_root / "antigravity-agents" / "sdd-builder.md"
            original_source_agent_bytes = source_agent.read_bytes()
            try:
                _inject_frontmatter_lines(source_agent, ["tools: [Read, Bash]"])
                bad_proc, bad_res = _run_packaging_cli(
                    [
                        "--export-bundle",
                        str(dest_dir),
                        "--force",
                        "--json",
                        "--plugin-root",
                        str(plugin_root),
                    ]
                )
                self.assertEqual(bad_proc.returncode, 1)
                self.assertEqual(bad_res.get("status"), "error")
                bad_codes = [err.get("code") for err in bad_res.get("errors", [])]
                self.assertIn("AGY001", bad_codes)
                self.assertTrue(marker_path.is_file())
                self.assertEqual(marker_path.read_bytes(), marker_bytes)
                self.assertEqual(
                    existing_plugin_json.read_bytes(), existing_plugin_json_bytes
                )
                self.assertEqual(
                    _snapshot_tree_sha256(dest_dir), initial_dest_snapshot
                )
                self.assertEqual(
                    _find_temp_packaging_artifacts(dest_dir.parent),
                    [],
                    "Resíduos temporários encontrados após falha por AGY001",
                )
            finally:
                source_agent.write_bytes(original_source_agent_bytes)

            # (3) Exportação bem-sucedida com --force substitui atomicamente e sem resíduos temporários
            ok_proc, ok_res = _run_packaging_cli(
                [
                    "--export-bundle",
                    str(dest_dir),
                    "--force",
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(ok_proc.returncode, 0)
            self.assertEqual(ok_res.get("status"), "ok")
            self.assertEqual(ok_res.get("action"), "export-bundle")
            self.assertEqual(ok_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(ok_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(ok_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertFalse(
                marker_path.exists(),
                "Arquivo marcador do bundle anterior não deveria existir após substituição atômica",
            )
            self.assertEqual(
                (dest_dir / "plugin.json").read_bytes(),
                (plugin_root / ".antigravity-plugin" / "plugin.json").read_bytes(),
            )
            self.assertEqual(
                len(list((dest_dir / "agents").glob("sdd-*.md"))),
                EXPECTED_AGENT_COUNT,
            )
            self._assert_exported_skills_complete(dest_dir, plugin_root)
            self.assertEqual(
                _find_temp_packaging_artifacts(dest_dir.parent),
                [],
                "Resíduos temporários encontrados após exportação atômica bem-sucedida",
            )

    # TC11 (F10) — AC6: atalho --install (sync + check + export atômico) em sucesso e aborto seguro
    def test_install_command_runs_sync_check_and_atomic_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            plugin_root, marketplace_root = _copy_isolated_fixture(tmp_path)
            dest_dir = tmp_path / "installed-antigravity"

            # (1) Remover propositalmente 1 perfil em antigravity-agents/ e rodar --install
            removed_profile = plugin_root / "antigravity-agents" / "sdd-builder.md"
            self.assertTrue(removed_profile.is_file())
            removed_profile.unlink()
            self.assertEqual(
                len(list((plugin_root / "antigravity-agents").glob("sdd-*.md"))),
                EXPECTED_AGENT_COUNT - 1,
            )

            inst_proc, inst_res = _run_packaging_cli(
                [
                    "--install",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                    "--marketplace-root",
                    str(marketplace_root),
                ]
            )
            self.assertEqual(inst_proc.returncode, 0)
            self.assertEqual(inst_res.get("status"), "ok")
            self.assertEqual(inst_res.get("action"), "install")
            self.assertEqual(
                inst_res.get("steps"),
                {"sync_agents": "ok", "check": "ok", "export_bundle": "ok"},
            )
            self.assertEqual(inst_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(inst_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(inst_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(inst_res.get("errors"), [])
            self.assertTrue(
                removed_profile.is_file(),
                "Etapa sync_agents de --install deveria restaurar o perfil removido",
            )
            self.assertEqual(
                len(list((plugin_root / "antigravity-agents").glob("sdd-*.md"))),
                EXPECTED_AGENT_COUNT,
            )
            self.assertEqual(_find_temp_packaging_artifacts(dest_dir.parent), [])

            # (2) Confirmar que --check-installed retorna exit 0 e integridade total
            chk_proc, chk_res = _run_packaging_cli(
                [
                    "--check-installed",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(chk_proc.returncode, 0)
            self.assertEqual(chk_res.get("status"), "ok")
            self.assertEqual(chk_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(chk_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(chk_res.get("mismatched_files"), 0)
            self.assertEqual(chk_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(chk_res.get("errors"), [])

            installed_snapshot_before = _snapshot_tree_sha256(dest_dir)

            # (3) Introduzir drift em copilot-agents/sdd-builder.agent.md -> falha no check (PKG005) sem alterar dest_dir
            copilot_agent = plugin_root / "copilot-agents" / "sdd-builder.agent.md"
            copilot_agent.write_bytes(
                copilot_agent.read_bytes() + b"\nLinha de drift intencional TC11.\n"
            )

            fail_proc, fail_res = _run_packaging_cli(
                [
                    "--install",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                    "--marketplace-root",
                    str(marketplace_root),
                ]
            )
            self.assertEqual(fail_proc.returncode, 1)
            self.assertEqual(fail_res.get("status"), "error")
            self.assertEqual(fail_res.get("action"), "install")
            self.assertEqual(
                fail_res.get("steps"),
                {"sync_agents": "ok", "check": "error", "export_bundle": "skipped"},
            )
            self.assertTrue(
                any(
                    err.get("code") == "PKG005"
                    and err.get("file") == "copilot-agents/sdd-builder.agent.md"
                    for err in fail_res.get("errors", [])
                ),
                f"Esperado PKG005 em copilot-agents/sdd-builder.agent.md, obtido: {fail_res.get('errors')}",
            )
            self.assertEqual(
                _snapshot_tree_sha256(dest_dir),
                installed_snapshot_before,
                "Falha no check durante --install não deve alterar o bundle já instalado",
            )
            self.assertEqual(_find_temp_packaging_artifacts(dest_dir.parent), [])

            post_chk_proc, post_chk_res = _run_packaging_cli(
                [
                    "--check-installed",
                    str(dest_dir),
                    "--json",
                    "--plugin-root",
                    str(plugin_root),
                ]
            )
            self.assertEqual(post_chk_proc.returncode, 0)
            self.assertEqual(post_chk_res.get("status"), "ok")

    # TC16 (F10) — AC6/AC7: fluxo CLI E2E sobre repositório real (--install -> --check-installed -> --export-bundle --force -> --check)
    def test_e2e_cli_install_check_installed_and_check_flow(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dest = Path(tmp) / "sdd-builder-plugin"
            source_agy_hashes_before = _sha256_dir_files(
                PLUGIN_ROOT / "antigravity-agents"
            )

            # (1) --install <tmp_dest> --json sobre o repositório real do worktree
            inst_proc, inst_res = _run_packaging_cli(
                ["--install", str(tmp_dest), "--json"]
            )
            self.assertEqual(inst_proc.returncode, 0)
            self.assertEqual(inst_res.get("status"), "ok")
            self.assertEqual(inst_res.get("action"), "install")
            self.assertEqual(
                inst_res.get("steps"),
                {"sync_agents": "ok", "check": "ok", "export_bundle": "ok"},
            )
            self.assertEqual(inst_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(inst_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(inst_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(inst_res.get("errors"), [])
            self.assertEqual(_find_temp_packaging_artifacts(tmp_dest.parent), [])
            self.assertEqual(
                _sha256_dir_files(PLUGIN_ROOT / "antigravity-agents"),
                source_agy_hashes_before,
            )

            # (2) --check-installed <tmp_dest> --json valida integridade do destino
            audit_proc, audit_res = _run_packaging_cli(
                ["--check-installed", str(tmp_dest), "--json"]
            )
            self.assertEqual(audit_proc.returncode, 0)
            self.assertEqual(audit_res.get("status"), "ok")
            self.assertEqual(audit_res.get("action"), "check-installed")
            self.assertEqual(audit_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(audit_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(audit_res.get("mismatched_files"), 0)
            self.assertEqual(audit_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(audit_res.get("errors"), [])
            audit_checked = audit_res.get("checked", {})
            self.assertIs(audit_checked.get("manifest_match"), True)
            self.assertIs(audit_checked.get("readme_match"), True)
            self._assert_exported_skills_complete(tmp_dest, PLUGIN_ROOT)

            # (3) --export-bundle <tmp_dest> --force --json + reauditoria confirma troca atômica sem resíduos
            exp_proc, exp_res = _run_packaging_cli(
                ["--export-bundle", str(tmp_dest), "--force", "--json"]
            )
            self.assertEqual(exp_proc.returncode, 0)
            self.assertEqual(exp_res.get("status"), "ok")
            self.assertEqual(exp_res.get("action"), "export-bundle")
            self.assertEqual(exp_res.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(exp_res.get("skill_count"), len(SHARED_SKILLS))
            self.assertEqual(exp_res.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(_find_temp_packaging_artifacts(tmp_dest.parent), [])

            reaudit_proc, reaudit_res = _run_packaging_cli(
                ["--check-installed", str(tmp_dest), "--json"]
            )
            self.assertEqual(reaudit_proc.returncode, 0)
            self.assertEqual(reaudit_res.get("status"), "ok")
            self.assertEqual(reaudit_res.get("mismatched_files"), 0)
            self.assertEqual(reaudit_res.get("forbidden_antigravity_tools_found"), 0)

            # (4) --check --json sobre o repositório real do worktree
            chk_proc, chk_res = _run_packaging_cli(["--check", "--json"])
            self.assertEqual(chk_proc.returncode, 0)
            self.assertEqual(chk_res.get("status"), "ok")
            self.assertEqual(chk_res.get("errors"), [])
            chk_checked = chk_res.get("checked", {})
            self.assertEqual(chk_checked.get("plugin_manifests"), 5)
            self.assertEqual(chk_checked.get("marketplace_manifests"), 4)
            self.assertIs(chk_checked.get("opencode_package"), True)
            self.assertEqual(chk_checked.get("agent_count"), EXPECTED_AGENT_COUNT)
            self.assertEqual(chk_checked.get("forbidden_antigravity_tools_found"), 0)
            self.assertEqual(_find_temp_packaging_artifacts(tmp_dest.parent), [])

    def test_logo_asset_exported_and_audited(self) -> None:
        """Garante que assets/logo.svg é declarado, exportado e auditado contra drift."""
        logo_src = PLUGIN_ROOT / "assets" / "logo.svg"
        self.assertTrue(logo_src.is_file(), "assets/logo.svg deve existir no plugin.")

        for rel_manifest in (
            ".antigravity-plugin/plugin.json",
            ".cursor-plugin/plugin.json",
            "plugin.json",
        ):
            data = json.loads((PLUGIN_ROOT / rel_manifest).read_text(encoding="utf-8"))
            self.assertEqual(data.get("logo"), "assets/logo.svg")

        for rel_marketplace in MARKETPLACE_MANIFEST_EXPECTED_NAMES:
            marketplace = json.loads(
                (MARKETPLACE_ROOT / rel_marketplace).read_text(encoding="utf-8")
            )
            entry = next(
                plugin
                for plugin in marketplace["plugins"]
                if plugin.get("name") == "sdd-builder-plugin"
            )
            self.assertEqual(entry.get("logo"), "assets/logo.svg")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dest = Path(tmp) / "installed-logo-check"
            exp_proc, exp_res = _run_packaging_cli(
                ["--export-bundle", str(tmp_dest), "--json"]
            )
            self.assertEqual(exp_proc.returncode, 0, exp_proc.stderr)
            self.assertEqual(exp_res.get("status"), "ok")
            exported_logo = tmp_dest / "assets" / "logo.svg"
            self.assertTrue(exported_logo.is_file())
            self.assertEqual(exported_logo.read_bytes(), logo_src.read_bytes())

            # Adultera logo instalado e verifica detecção AGY003
            exported_logo.write_text("<svg/>", encoding="utf-8")
            audit_proc, audit_res = _run_packaging_cli(
                ["--check-installed", str(tmp_dest), "--json"]
            )
            self.assertEqual(audit_proc.returncode, 1)
            self.assertEqual(audit_res.get("status"), "error")
            codes = [err.get("code") for err in audit_res.get("errors", [])]
            self.assertIn("AGY003", codes)


if __name__ == "__main__":
    unittest.main()
