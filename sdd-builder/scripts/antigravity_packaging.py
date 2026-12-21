#!/usr/bin/env python3
"""Empacotamento, sincronização e validação determinística do sdd-builder para Antigravity.

Compatível com Python 3.9+ utilizando exclusivamente a biblioteca padrão (stdlib).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

PLUGIN_NAME = "sdd-builder-plugin"
EXPECTED_AGENT_COUNT = 13
EXPECTED_SKILL_COUNT = 7
DEFAULT_ANTIGRAVITY_DEST = (
    Path.home() / ".gemini" / "config" / "plugins" / "sdd-builder-plugin"
)
IGNORED_BUNDLE_NAMES: frozenset[str] = frozenset({"__pycache__", ".DS_Store"})
IGNORED_BUNDLE_SUFFIXES: Tuple[str, ...] = (".pyc",)
BUNDLE_TOP_LEVEL_ENTRIES: frozenset[str] = frozenset(
    {"plugin.json", "agents", "skills", "README.md", "assets"}
)
VALID_LOGO_SUFFIXES: Tuple[str, ...] = (".svg", ".png", ".jpg", ".jpeg", ".webp")
_DEFAULT_DEST_SENTINEL = object()

COORDINATOR_SLUGS: frozenset[str] = frozenset(
    {
        "sdd-builder",
        "sdd-solution-builder",
        "sdd-prd-builder",
        "sdd-spec-builder",
        "sdd-feature-builder",
    }
)

FORBIDDEN_CLAUDE_TOOLS: Tuple[str, ...] = (
    "Read",
    "Glob",
    "Grep",
    "Write",
    "Edit",
    "Bash",
    "Task",
)

FORBIDDEN_TOOLS_REGEX = re.compile(
    r"\b(" + "|".join(re.escape(tool) for tool in FORBIDDEN_CLAUDE_TOOLS) + r")\b"
)
TOOLS_KEY_REGEX = re.compile(r"(?m)^\s*tools\s*:")
FRONTMATTER_SPLIT_REGEX = re.compile(
    r"\A---(?:\r?\n)(.*?)^---(?:\r?\n|\Z)",
    re.DOTALL | re.MULTILINE,
)
TOP_LEVEL_KEY_REGEX = re.compile(r"^([A-Za-z_][A-Za-z0-9_-]*)\s*:(.*)$")

PLUGIN_MANIFEST_RELPATHS: Dict[str, str] = {
    "claude": ".claude-plugin/plugin.json",
    "cursor": ".cursor-plugin/plugin.json",
    "copilot": ".plugin/plugin.json",
    "antigravity": ".antigravity-plugin/plugin.json",
    "grok": "plugin.json",
}

COMMON_PLUGIN_FIELDS: Tuple[str, ...] = (
    "name",
    "version",
    "description",
    "keywords",
    "author",
    "license",
)

MARKETPLACE_MANIFEST_EXPECTED_NAMES: Dict[str, str] = {
    "marketplace.json": "markv-ai-plugins",
    ".claude-plugin/marketplace.json": "markv-ai-plugins",
    ".cursor-plugin/marketplace.json": "markv-ai-plugins",
    ".github/plugin/marketplace.json": "arquiteto-movel-plugins",
}

OPENCODE_PACKAGE_RELPATH = "opencode/package.json"
HOST_NAMES: List[str] = ["claude", "cursor", "copilot", "antigravity", "grok"]


class FrontmatterError(ValueError):
    """Erro de parsing ou formato inválido de frontmatter YAML."""


class PackagingError(Exception):
    """Erro controlado de empacotamento com código determinístico e exit code."""

    def __init__(
        self,
        code: str,
        message: str,
        file: str = "",
        exit_code: int = 1,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.file = file
        self.exit_code = exit_code

    def to_error_dict(self) -> Dict[str, str]:
        return {
            "code": self.code,
            "file": self.file,
            "message": self.message,
        }


def _read_utf8_exact(path: Path) -> str:
    """Lê arquivo em UTF-8 preservando quebras de linha exatas (byte-a-byte)."""
    return path.read_bytes().decode("utf-8")


def _split_frontmatter(content: str) -> Tuple[str, str]:
    """Separa o frontmatter bruto do corpo Markdown preservando o corpo byte-a-byte."""
    match = FRONTMATTER_SPLIT_REGEX.match(content)
    if match is None:
        raise FrontmatterError(
            "Frontmatter YAML ausente ou delimitadores '---' inválidos."
        )
    raw_frontmatter = match.group(1)
    body = content[match.end() :]
    return raw_frontmatter, body


def _parse_scalar(raw_value: str) -> Any:
    """Converte um escalar YAML simples para tipo Python."""
    value = raw_value.strip()
    if not value:
        return ""
    if value == "true":
        return True
    if value == "false":
        return False
    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise FrontmatterError(
                f"String entre aspas duplas inválida no frontmatter: {value!r}"
            ) from exc
        if not isinstance(parsed, str):
            raise FrontmatterError(f"Valor escalar inesperado: {value!r}")
        return parsed
    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise FrontmatterError(
                f"String entre aspas simples não fechada no frontmatter: {value!r}"
            )
        return value[1:-1].replace("''", "'")
    return value


def _parse_inline_list(raw_value: str) -> List[Any]:
    """Faz parse de uma lista inline JSON/YAML (ex.: [\"bash\", \"edit\"])."""
    value = raw_value.strip()
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        if not (value.startswith("[") and value.endswith("]")):
            raise FrontmatterError(f"Lista inline inválida: {value!r}")
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(part) for part in inner.split(",")]
    if not isinstance(parsed, list):
        raise FrontmatterError(f"Esperada lista JSON/YAML, obtido: {value!r}")
    return parsed


def _fold_block_lines(lines: Sequence[str], style: str) -> str:
    """Processa block scalars YAML ('>' folded ou '|' literal)."""
    non_empty = [line for line in lines if line.strip() != ""]
    if not non_empty:
        return ""
    min_indent = min(len(line) - len(line.lstrip(" ")) for line in non_empty)
    stripped_lines = [
        line[min_indent:] if len(line) >= min_indent else "" for line in lines
    ]

    if style.startswith("|"):
        return "\n".join(stripped_lines).rstrip("\n")

    paragraphs: List[str] = []
    current_parts: List[str] = []
    for line in stripped_lines:
        if line.strip() == "":
            if current_parts:
                paragraphs.append(" ".join(current_parts))
                current_parts = []
        else:
            current_parts.append(line.strip())
    if current_parts:
        paragraphs.append(" ".join(current_parts))
    return "\n".join(paragraphs)


def _parse_frontmatter_mapping(raw_frontmatter: str) -> Dict[str, Any]:
    """Faz parse de um bloco de frontmatter YAML suportado pelos hosts do plugin."""
    lines = raw_frontmatter.splitlines()
    data: Dict[str, Any] = {}
    idx = 0
    total = len(lines)

    while idx < total:
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue

        if line[0].isspace():
            raise FrontmatterError(
                f"Linha indentada inesperada fora de bloco na linha {idx + 1}: {line!r}"
            )

        match = TOP_LEVEL_KEY_REGEX.match(line)
        if match is None:
            raise FrontmatterError(
                f"Entrada de frontmatter inválida na linha {idx + 1}: {line!r}"
            )

        key = match.group(1)
        rest = match.group(2).strip()
        if key in data:
            raise FrontmatterError(f"Chave duplicada no frontmatter: {key!r}")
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
                if next_line[0].isspace():
                    raise FrontmatterError(
                        f"Item de lista inválido em {key!r} na linha {idx + 1}: {next_line!r}"
                    )
                break
            data[key] = items
            continue

        if rest.startswith("["):
            data[key] = _parse_inline_list(rest)
            continue

        data[key] = _parse_scalar(rest)

    return data


def parse_frontmatter(content: str) -> Tuple[Dict[str, Any], str]:
    """Faz parse do frontmatter YAML e retorna (dicionário, corpo_markdown_exato)."""
    raw_frontmatter, body = _split_frontmatter(content)
    parsed = _parse_frontmatter_mapping(raw_frontmatter)
    return parsed, body


def _extract_raw_field_lines(raw_frontmatter: str, field_name: str) -> Optional[List[str]]:
    """Extrai as linhas originais de um campo do frontmatter para preservação fiel."""
    lines = raw_frontmatter.splitlines()
    total = len(lines)
    idx = 0
    while idx < total:
        line = lines[idx]
        match = TOP_LEVEL_KEY_REGEX.match(line)
        if match and match.group(1) == field_name:
            captured = [line]
            idx += 1
            while idx < total:
                next_line = lines[idx]
                if next_line.strip() == "":
                    # Inclui linha em branco apenas se a próxima linha não-vazia continuar indentada
                    lookahead = idx + 1
                    while lookahead < total and lines[lookahead].strip() == "":
                        lookahead += 1
                    if lookahead < total and (
                        lines[lookahead].startswith(" ")
                        or lines[lookahead].startswith("\t")
                    ):
                        captured.append(next_line)
                        idx += 1
                        continue
                    break
                if next_line.startswith(" ") or next_line.startswith("\t"):
                    captured.append(next_line)
                    idx += 1
                    continue
                break
            return captured
        idx += 1
    return None


def _extract_raw_inline_value(raw_frontmatter: str, field_name: str) -> Optional[str]:
    """Retorna o valor inline bruto de um campo de topo no frontmatter, se existir."""
    for line in raw_frontmatter.splitlines():
        match = TOP_LEVEL_KEY_REGEX.match(line)
        if match and match.group(1) == field_name:
            return match.group(2).strip()
    return None


def _find_forbidden_antigravity_tools(
    raw_frontmatter: str, parsed_frontmatter: Optional[Dict[str, Any]] = None
) -> Tuple[bool, List[str]]:
    """Detecta campo `tools:` e identificadores de ferramentas Claude Code no frontmatter."""
    has_tools_field = bool(TOOLS_KEY_REGEX.search(raw_frontmatter))
    if parsed_frontmatter is not None and "tools" in parsed_frontmatter:
        has_tools_field = True
    found_tokens = FORBIDDEN_TOOLS_REGEX.findall(raw_frontmatter)
    return has_tools_field, found_tokens


def _render_antigravity_agent(
    slug: str,
    raw_frontmatter: str,
    parsed_frontmatter: Dict[str, Any],
    body: str,
) -> str:
    """Renderiza o perfil Antigravity determinístico preservando o corpo byte-a-byte."""
    name = parsed_frontmatter.get("name")
    description = parsed_frontmatter.get("description")
    skills = parsed_frontmatter.get("skills")

    if not isinstance(name, str) or name != slug:
        raise PackagingError(
            "PKG006",
            f"Campo 'name' inválido em agents/{slug}.md (esperado '{slug}', obtido {name!r}).",
            file=f"agents/{slug}.md",
            exit_code=1,
        )
    if not isinstance(description, str) or not description.strip():
        raise PackagingError(
            "PKG006",
            f"Campo 'description' ausente ou vazio em agents/{slug}.md.",
            file=f"agents/{slug}.md",
            exit_code=1,
        )
    if not isinstance(skills, list) or not skills or not all(
        isinstance(skill, str) and skill.strip() for skill in skills
    ):
        raise PackagingError(
            "PKG006",
            f"Campo 'skills' ausente ou inválido em agents/{slug}.md.",
            file=f"agents/{slug}.md",
            exit_code=1,
        )

    fm_lines: List[str] = ["---", f"name: {name}"]

    raw_desc_lines = _extract_raw_field_lines(raw_frontmatter, "description")
    if raw_desc_lines:
        fm_lines.extend(raw_desc_lines)
    else:
        fm_lines.append(f"description: {json.dumps(description, ensure_ascii=False)}")

    fm_lines.append("model: inherit")
    if slug in COORDINATOR_SLUGS:
        fm_lines.append("mainAgent: true")
    fm_lines.append("subagent: true")
    fm_lines.append("skills:")
    for skill in skills:
        fm_lines.append(f"  - {skill}")
    fm_lines.append("---")

    rendered_fm_content = "\n".join(fm_lines[1:-1]) + "\n"
    has_tools, found_tokens = _find_forbidden_antigravity_tools(rendered_fm_content)
    if has_tools or found_tokens:
        raise PackagingError(
            "AGY001",
            (
                f"Perfil Antigravity gerado para '{slug}' contém campo 'tools:' ou "
                f"ferramentas proibidas: {sorted(set(found_tokens))}"
            ),
            file=f"antigravity-agents/{slug}.md",
            exit_code=1,
        )

    return "\n".join(fm_lines) + "\n" + body


def sync_agents(plugin_root: Path) -> Dict[str, Any]:
    """Regenera determinística e idempotentemente os 13 perfis em antigravity-agents/."""
    plugin_root = Path(plugin_root)
    if not plugin_root.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório raiz do plugin inexistente: {plugin_root}",
            file=str(plugin_root),
            exit_code=2,
        )

    source_dir = plugin_root / "agents"
    if not source_dir.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório de agentes canônicos inexistente: {source_dir}",
            file=str(source_dir),
            exit_code=2,
        )

    source_files = sorted(source_dir.glob("sdd-*.md"))
    source_slugs = {path.stem for path in source_files}
    if len(source_files) != EXPECTED_AGENT_COUNT:
        raise PackagingError(
            "PKG004",
            (
                f"Esperados {EXPECTED_AGENT_COUNT} agentes canônicos em {source_dir}, "
                f"encontrados {len(source_files)}."
            ),
            file="agents/",
            exit_code=1,
        )

    missing_coordinators = sorted(COORDINATOR_SLUGS - source_slugs)
    if missing_coordinators:
        raise PackagingError(
            "PKG004",
            f"Agentes coordenadores ausentes em agents/: {missing_coordinators}",
            file="agents/",
            exit_code=1,
        )

    rendered_files: Dict[str, bytes] = {}
    for source_path in source_files:
        slug = source_path.stem
        try:
            content = _read_utf8_exact(source_path)
            raw_fm, body = _split_frontmatter(content)
            parsed_fm = _parse_frontmatter_mapping(raw_fm)
        except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
            raise PackagingError(
                "PKG006",
                f"Falha ao ler/parsear agents/{source_path.name}: {exc}",
                file=f"agents/{source_path.name}",
                exit_code=1,
            ) from exc

        rendered_text = _render_antigravity_agent(slug, raw_fm, parsed_fm, body)
        rendered_files[f"{slug}.md"] = rendered_text.encode("utf-8")

    target_dir = plugin_root / "antigravity-agents"
    target_dir.mkdir(parents=True, exist_ok=True)

    # Remove arquivos sdd-*.md obsoletos que não façam parte dos 13 agentes canônicos
    for existing in sorted(target_dir.glob("sdd-*.md")):
        if existing.name not in rendered_files:
            existing.unlink()

    synced_relpaths: List[str] = []
    for filename in sorted(rendered_files.keys()):
        target_path = target_dir / filename
        new_bytes = rendered_files[filename]
        if not target_path.exists() or target_path.read_bytes() != new_bytes:
            target_path.write_bytes(new_bytes)
        synced_relpaths.append(f"antigravity-agents/{filename}")

    return {
        "status": "ok",
        "action": "sync-agents",
        "plugin": PLUGIN_NAME,
        "agents_synced": len(synced_relpaths),
        "files": synced_relpaths,
    }


def _validate_antigravity_agent_file(
    agent_path: Path,
    rel_label: str,
    canonical_fm: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, str]], int]:
    """Valida um perfil Antigravity individual retornando (erros, contagem_tools_proibidas)."""
    errors: List[Dict[str, str]] = []
    forbidden_count = 0
    slug = agent_path.stem

    try:
        content = _read_utf8_exact(agent_path)
        raw_fm, _ = _split_frontmatter(content)
    except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Frontmatter ausente ou malformado: {exc}",
            }
        )
        return errors, forbidden_count

    parsed_fm: Optional[Dict[str, Any]] = None
    try:
        parsed_fm = _parse_frontmatter_mapping(raw_fm)
    except FrontmatterError as exc:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Frontmatter YAML inválido: {exc}",
            }
        )

    has_tools, found_tokens = _find_forbidden_antigravity_tools(raw_fm, parsed_fm)
    if has_tools or found_tokens:
        forbidden_count += max(1, len(found_tokens)) if has_tools else len(found_tokens)
        details: List[str] = []
        if has_tools:
            details.append("campo 'tools:' proibido presente")
        if found_tokens:
            unique_tokens = sorted(set(found_tokens))
            details.append(f"ferramentas Claude Code proibidas: {', '.join(unique_tokens)}")
        errors.append(
            {
                "code": "AGY001",
                "file": rel_label,
                "message": "; ".join(details),
            }
        )

    if parsed_fm is None:
        return errors, forbidden_count

    if parsed_fm.get("name") != slug:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Campo 'name' deve ser '{slug}', obtido {parsed_fm.get('name')!r}.",
            }
        )

    desc = parsed_fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'description' ausente ou vazio.",
            }
        )
    elif canonical_fm is not None and desc != canonical_fm.get("description"):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'description' diverge do agente canônico em agents/.",
            }
        )

    if parsed_fm.get("model") != "inherit":
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": (
                    f"Campo 'model' deve ser 'inherit', obtido {parsed_fm.get('model')!r}."
                ),
            }
        )

    if parsed_fm.get("subagent") is not True:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": (
                    f"Campo 'subagent' deve ser true, obtido {parsed_fm.get('subagent')!r}."
                ),
            }
        )

    if slug in COORDINATOR_SLUGS:
        if parsed_fm.get("mainAgent") is not True:
            errors.append(
                {
                    "code": "PKG006",
                    "file": rel_label,
                    "message": (
                        f"Coordenador '{slug}' deve declarar 'mainAgent: true'."
                    ),
                }
            )
    else:
        if "mainAgent" in parsed_fm:
            errors.append(
                {
                    "code": "PKG006",
                    "file": rel_label,
                    "message": (
                        f"Especialista '{slug}' não deve declarar 'mainAgent' "
                        f"(obtido {parsed_fm.get('mainAgent')!r})."
                    ),
                }
            )

    skills = parsed_fm.get("skills")
    if not isinstance(skills, list) or not skills or not all(
        isinstance(item, str) and item.strip() for item in skills
    ):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'skills' deve ser uma lista não vazia de strings.",
            }
        )
    elif canonical_fm is not None and skills != canonical_fm.get("skills"):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'skills' diverge da lista declarada em agents/.",
            }
        )

    return errors, forbidden_count


def _is_ignored_bundle_entry(name: str) -> bool:
    """Retorna True se o arquivo ou diretório deve ser ignorado no bundle."""
    return name in IGNORED_BUNDLE_NAMES or any(
        name.endswith(suffix) for suffix in IGNORED_BUNDLE_SUFFIXES
    )


def _sha256_file(path: Path) -> str:
    """Calcula o hash SHA-256 hexadecimal de um arquivo de forma determinística."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _collect_tree_files(root_dir: Path) -> Dict[str, Path]:
    """Coleta arquivos regulares sob root_dir ignorando artefatos transitórios."""
    collected: Dict[str, Path] = {}
    if not root_dir.is_dir():
        return collected
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = sorted(
            dirname for dirname in dirnames if not _is_ignored_bundle_entry(dirname)
        )
        base = Path(dirpath)
        for filename in sorted(filenames):
            if _is_ignored_bundle_entry(filename):
                continue
            full_path = base / filename
            rel_posix = full_path.relative_to(root_dir).as_posix()
            collected[rel_posix] = full_path
    return collected


def _list_skill_dirs(skills_dir: Path) -> List[str]:
    """Lista os nomes de skills válidas (subdiretórios contendo SKILL.md)."""
    if not skills_dir.is_dir():
        return []
    return sorted(
        entry.name
        for entry in skills_dir.iterdir()
        if entry.is_dir()
        and not _is_ignored_bundle_entry(entry.name)
        and (entry / "SKILL.md").is_file()
    )


def _remove_path(path: Path) -> None:
    """Remove arquivo, symlink ou diretório com segurança sem seguir symlinks."""
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _audit_bundle_directory(
    plugin_root: Path,
    bundle_dir: Path,
) -> Dict[str, Any]:
    """Audita integridade, 0 tools proibidas e paridade SHA-256 de um bundle contra a fonte."""
    plugin_root = Path(plugin_root)
    bundle_dir = Path(bundle_dir)

    if not plugin_root.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório raiz do plugin inexistente: {plugin_root}",
            file=str(plugin_root),
            exit_code=2,
        )

    manifest_src = plugin_root / ".antigravity-plugin" / "plugin.json"
    agents_src = plugin_root / "antigravity-agents"
    skills_src = plugin_root / "skills"
    readme_src = plugin_root / "README.md"

    for required_path, label in (
        (manifest_src, ".antigravity-plugin/plugin.json"),
        (agents_src, "antigravity-agents/"),
        (skills_src, "skills/"),
        (readme_src, "README.md"),
    ):
        if not required_path.exists():
            raise PackagingError(
                "AGY002",
                f"Artefato de origem obrigatório ausente para auditoria: {label}",
                file=label,
                exit_code=2,
            )

    try:
        source_manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
        if not isinstance(source_manifest, dict):
            raise ValueError("Raiz do JSON deve ser um objeto.")
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise PackagingError(
            "PKG001",
            f"Manifesto .antigravity-plugin/plugin.json inválido: {exc}",
            file=".antigravity-plugin/plugin.json",
            exit_code=1,
        ) from exc

    plugin_name = str(source_manifest.get("name", PLUGIN_NAME))
    plugin_version = str(source_manifest.get("version", ""))

    errors: List[Dict[str, str]] = []
    manifest_match = True
    readme_match = True
    mismatched_files = 0
    forbidden_tools_found = 0
    agent_count = 0
    skill_count = 0

    # 1. Valida plugin.json (existência, JSON válido e paridade SHA-256/versão)
    installed_manifest = bundle_dir / "plugin.json"
    if not installed_manifest.is_file():
        manifest_match = False
        mismatched_files += 1
        errors.append(
            {
                "code": "AGY003",
                "file": "plugin.json",
                "message": "Arquivo obrigatório 'plugin.json' ausente no bundle.",
            }
        )
    else:
        try:
            installed_manifest_data = json.loads(
                installed_manifest.read_text(encoding="utf-8")
            )
            if not isinstance(installed_manifest_data, dict):
                raise ValueError("Raiz do JSON deve ser um objeto.")
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            manifest_match = False
            mismatched_files += 1
            errors.append(
                {
                    "code": "PKG001",
                    "file": "plugin.json",
                    "message": f"Manifesto plugin.json inválido sintaticamente: {exc}",
                }
            )
        else:
            if (
                installed_manifest_data.get("version") != source_manifest.get("version")
                or _sha256_file(installed_manifest) != _sha256_file(manifest_src)
            ):
                manifest_match = False
                mismatched_files += 1
                errors.append(
                    {
                        "code": "AGY003",
                        "file": "plugin.json",
                        "message": (
                            "Hash ou versão de plugin.json instalado diverge de "
                            ".antigravity-plugin/plugin.json da fonte."
                        ),
                    }
                )

    # 2. Valida agents/ (13 agentes, 0 tools proibidas AGY001, paridade SHA-256 e sem extras)
    source_agents: Dict[str, Path] = {
        path.name: path for path in sorted(agents_src.glob("sdd-*.md"))
    }
    installed_agents_dir = bundle_dir / "agents"
    if not installed_agents_dir.is_dir():
        mismatched_files += max(1, len(source_agents))
        errors.append(
            {
                "code": "AGY003",
                "file": "agents/",
                "message": "Diretório obrigatório 'agents/' ausente no bundle.",
            }
        )
    else:
        installed_sdd_agents: Dict[str, Path] = {
            path.name: path for path in sorted(installed_agents_dir.glob("sdd-*.md"))
        }
        installed_all_agent_files = _collect_tree_files(installed_agents_dir)
        agent_count = len(installed_sdd_agents)

        if agent_count != EXPECTED_AGENT_COUNT:
            errors.append(
                {
                    "code": "AGY003",
                    "file": "agents/",
                    "message": (
                        f"Esperados {EXPECTED_AGENT_COUNT} agentes em agents/, "
                        f"encontrados {agent_count}."
                    ),
                }
            )

        for name in sorted(installed_sdd_agents.keys()):
            agent_errors, found_count = _validate_antigravity_agent_file(
                installed_sdd_agents[name], f"agents/{name}"
            )
            forbidden_tools_found += found_count
            errors.extend(agent_errors)

        for missing_name in sorted(
            set(source_agents.keys()) - set(installed_all_agent_files.keys())
        ):
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": f"agents/{missing_name}",
                    "message": (
                        f"Agente obrigatório 'agents/{missing_name}' ausente no bundle."
                    ),
                }
            )

        for extra_rel in sorted(
            set(installed_all_agent_files.keys()) - set(source_agents.keys())
        ):
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": f"agents/{extra_rel}",
                    "message": (
                        f"Arquivo extra não sincronizado encontrado em 'agents/{extra_rel}'."
                    ),
                }
            )

        for common_name in sorted(
            set(source_agents.keys()) & set(installed_all_agent_files.keys())
        ):
            if _sha256_file(installed_all_agent_files[common_name]) != _sha256_file(
                source_agents[common_name]
            ):
                mismatched_files += 1
                errors.append(
                    {
                        "code": "AGY003",
                        "file": f"agents/{common_name}",
                        "message": (
                            f"Hash SHA-256 de 'agents/{common_name}' diverge de "
                            f"'antigravity-agents/{common_name}'."
                        ),
                    }
                )

    # 3. Valida skills/ (7 skills compartilhadas, paridade SHA-256 recursiva e sem extras)
    source_skill_files = _collect_tree_files(skills_src)
    installed_skills_dir = bundle_dir / "skills"
    if not installed_skills_dir.is_dir():
        mismatched_files += max(1, len(source_skill_files))
        errors.append(
            {
                "code": "AGY003",
                "file": "skills/",
                "message": "Diretório obrigatório 'skills/' ausente no bundle.",
            }
        )
    else:
        installed_skill_dirs = _list_skill_dirs(installed_skills_dir)
        skill_count = len(installed_skill_dirs)
        if skill_count != EXPECTED_SKILL_COUNT:
            errors.append(
                {
                    "code": "AGY003",
                    "file": "skills/",
                    "message": (
                        f"Esperadas {EXPECTED_SKILL_COUNT} skills compartilhadas em skills/, "
                        f"encontradas {skill_count}."
                    ),
                }
            )

        installed_skill_files = _collect_tree_files(installed_skills_dir)
        for missing_rel in sorted(
            set(source_skill_files.keys()) - set(installed_skill_files.keys())
        ):
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": f"skills/{missing_rel}",
                    "message": (
                        f"Arquivo obrigatório 'skills/{missing_rel}' ausente no bundle."
                    ),
                }
            )

        for extra_rel in sorted(
            set(installed_skill_files.keys()) - set(source_skill_files.keys())
        ):
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": f"skills/{extra_rel}",
                    "message": (
                        f"Arquivo extra não sincronizado encontrado em 'skills/{extra_rel}'."
                    ),
                }
            )

        for common_rel in sorted(
            set(source_skill_files.keys()) & set(installed_skill_files.keys())
        ):
            if _sha256_file(installed_skill_files[common_rel]) != _sha256_file(
                source_skill_files[common_rel]
            ):
                mismatched_files += 1
                errors.append(
                    {
                        "code": "AGY003",
                        "file": f"skills/{common_rel}",
                        "message": (
                            f"Hash SHA-256 de 'skills/{common_rel}' diverge da fonte."
                        ),
                    }
                )

    # 4. Valida README.md
    installed_readme = bundle_dir / "README.md"
    if not installed_readme.is_file():
        readme_match = False
        mismatched_files += 1
        errors.append(
            {
                "code": "AGY003",
                "file": "README.md",
                "message": "Arquivo obrigatório 'README.md' ausente no bundle.",
            }
        )
    elif _sha256_file(installed_readme) != _sha256_file(readme_src):
        readme_match = False
        mismatched_files += 1
        errors.append(
            {
                "code": "AGY003",
                "file": "README.md",
                "message": "Hash SHA-256 de 'README.md' diverge da fonte.",
            }
        )

    # 4.1 Valida assets/ (quando presente na fonte) e logo declarado no manifesto
    assets_src = plugin_root / "assets"
    has_source_assets = assets_src.is_dir()
    if has_source_assets:
        source_asset_files = _collect_tree_files(assets_src)
        installed_assets_dir = bundle_dir / "assets"
        if not installed_assets_dir.is_dir():
            mismatched_files += max(1, len(source_asset_files))
            errors.append(
                {
                    "code": "AGY003",
                    "file": "assets/",
                    "message": "Diretório obrigatório 'assets/' ausente no bundle.",
                }
            )
        else:
            installed_asset_files = _collect_tree_files(installed_assets_dir)
            for missing_rel in sorted(
                set(source_asset_files.keys()) - set(installed_asset_files.keys())
            ):
                mismatched_files += 1
                errors.append(
                    {
                        "code": "AGY003",
                        "file": f"assets/{missing_rel}",
                        "message": (
                            f"Arquivo obrigatório 'assets/{missing_rel}' ausente no bundle."
                        ),
                    }
                )
            for extra_rel in sorted(
                set(installed_asset_files.keys()) - set(source_asset_files.keys())
            ):
                mismatched_files += 1
                errors.append(
                    {
                        "code": "AGY003",
                        "file": f"assets/{extra_rel}",
                        "message": (
                            f"Arquivo extra não sincronizado encontrado em 'assets/{extra_rel}'."
                        ),
                    }
                )
            for common_rel in sorted(
                set(source_asset_files.keys()) & set(installed_asset_files.keys())
            ):
                if _sha256_file(installed_asset_files[common_rel]) != _sha256_file(
                    source_asset_files[common_rel]
                ):
                    mismatched_files += 1
                    errors.append(
                        {
                            "code": "AGY003",
                            "file": f"assets/{common_rel}",
                            "message": (
                                f"Hash SHA-256 de 'assets/{common_rel}' diverge da fonte."
                            ),
                        }
                    )

    logo_rel = source_manifest.get("logo")
    if isinstance(logo_rel, str) and logo_rel.strip():
        installed_logo = bundle_dir / logo_rel
        if not installed_logo.is_file():
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": logo_rel,
                    "message": f"Arquivo de logo declarado '{logo_rel}' ausente no bundle.",
                }
            )

    # 5. Detecta entradas extras inesperadas na raiz do bundle
    allowed_top_level = (
        BUNDLE_TOP_LEVEL_ENTRIES
        if has_source_assets
        else BUNDLE_TOP_LEVEL_ENTRIES - {"assets"}
    )
    for entry in sorted(bundle_dir.iterdir(), key=lambda p: p.name):
        if _is_ignored_bundle_entry(entry.name):
            continue
        if entry.name not in allowed_top_level:
            mismatched_files += 1
            errors.append(
                {
                    "code": "AGY003",
                    "file": entry.name,
                    "message": (
                        f"Entrada extra não sincronizada encontrada na raiz do bundle: "
                        f"'{entry.name}'."
                    ),
                }
            )

    return {
        "status": "ok" if not errors else "error",
        "plugin": plugin_name,
        "version": plugin_version,
        "checked": {
            "manifest_match": manifest_match,
            "agent_count": agent_count,
            "skill_count": skill_count,
            "readme_match": readme_match,
            "forbidden_antigravity_tools_found": forbidden_tools_found,
            "mismatched_files": mismatched_files,
        },
        "errors": errors,
    }


def _validate_staged_bundle(
    plugin_root: Path,
    staged_dir: Path,
) -> Dict[str, Any]:
    """Executa pós-validação completa do bundle no staging antes da troca atômica."""
    audit = _audit_bundle_directory(plugin_root, staged_dir)
    if audit["errors"]:
        agy001_errors = [err for err in audit["errors"] if err["code"] == "AGY001"]
        first_error = agy001_errors[0] if agy001_errors else audit["errors"][0]
        raise PackagingError(
            first_error["code"],
            first_error["message"],
            file=first_error["file"],
            exit_code=1,
        )
    return audit["checked"]


def export_bundle(
    plugin_root: Path,
    dest_dir: Path,
    force: bool = False,
) -> Dict[str, Any]:
    """Exporta atomicamente um bundle Antigravity no diretório de destino via staging irmão."""
    plugin_root = Path(plugin_root)
    dest_dir = Path(dest_dir)

    if not plugin_root.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório raiz do plugin inexistente: {plugin_root}",
            file=str(plugin_root),
            exit_code=2,
        )

    resolved_root = plugin_root.resolve()
    resolved_dest = dest_dir.resolve()
    if resolved_dest == resolved_root or resolved_dest in resolved_root.parents:
        raise PackagingError(
            "AGY002",
            f"Destino inválido (não pode coincidir ou conter a raiz do plugin): {dest_dir}",
            file=str(dest_dir),
            exit_code=2,
        )

    if dest_dir.exists() or dest_dir.is_symlink():
        if not force:
            raise PackagingError(
                "AGY002",
                (
                    f"Destino '{dest_dir}' já existe. Use --force para sobrescrever "
                    "o bundle Antigravity."
                ),
                file=str(dest_dir),
                exit_code=2,
            )

    manifest_src = plugin_root / ".antigravity-plugin" / "plugin.json"
    agents_src = plugin_root / "antigravity-agents"
    skills_src = plugin_root / "skills"
    readme_src = plugin_root / "README.md"

    for required_path, label in (
        (manifest_src, ".antigravity-plugin/plugin.json"),
        (agents_src, "antigravity-agents/"),
        (skills_src, "skills/"),
        (readme_src, "README.md"),
    ):
        if not required_path.exists():
            raise PackagingError(
                "AGY002",
                f"Artefato de origem obrigatório ausente para exportação: {label}",
                file=label,
                exit_code=2,
            )

    # Valida manifesto Antigravity antes de criar staging
    try:
        manifest_data = json.loads(manifest_src.read_text(encoding="utf-8"))
        if not isinstance(manifest_data, dict):
            raise ValueError("Raiz do JSON deve ser um objeto.")
    except (OSError, ValueError) as exc:
        raise PackagingError(
            "PKG001",
            f"Manifesto .antigravity-plugin/plugin.json inválido: {exc}",
            file=".antigravity-plugin/plugin.json",
            exit_code=1,
        ) from exc

    for forbidden_key in ("agents", "skills"):
        if forbidden_key in manifest_data:
            raise PackagingError(
                "PKG003",
                f"Campo proibido '{forbidden_key}' presente em .antigravity-plugin/plugin.json.",
                file=".antigravity-plugin/plugin.json",
                exit_code=1,
            )

    display_name = manifest_data.get("displayName")
    if not isinstance(display_name, str) or not display_name.strip():
        raise PackagingError(
            "PKG003",
            "Campo obrigatório 'displayName' ausente ou vazio em .antigravity-plugin/plugin.json.",
            file=".antigravity-plugin/plugin.json",
            exit_code=1,
        )

    logo_value = manifest_data.get("logo")
    if logo_value is not None:
        logo_error = _validate_logo_field(logo_value, plugin_root)
        if logo_error is not None:
            raise PackagingError(
                "PKG003",
                logo_error,
                file=".antigravity-plugin/plugin.json",
                exit_code=1,
            )

    # Valida os 13 perfis em antigravity-agents/ antes de criar staging
    agent_files = sorted(agents_src.glob("sdd-*.md"))
    if len(agent_files) != EXPECTED_AGENT_COUNT:
        raise PackagingError(
            "PKG004",
            (
                f"Esperados {EXPECTED_AGENT_COUNT} perfis em antigravity-agents/, "
                f"encontrados {len(agent_files)}."
            ),
            file="antigravity-agents/",
            exit_code=1,
        )

    for agent_path in agent_files:
        agent_errors, _ = _validate_antigravity_agent_file(
            agent_path, f"antigravity-agents/{agent_path.name}"
        )
        if agent_errors:
            first_error = agent_errors[0]
            raise PackagingError(
                first_error["code"],
                first_error["message"],
                file=first_error["file"],
                exit_code=1,
            )

    # Monta o bundle em staging temporário irmão no mesmo filesystem
    parent_dir = dest_dir.parent
    try:
        parent_dir.mkdir(parents=True, exist_ok=True)
        staging_prefix = f".{dest_dir.name}.staging-{os.getpid()}-{secrets.token_hex(6)}-"
        staging_dir = Path(tempfile.mkdtemp(prefix=staging_prefix, dir=str(parent_dir)))
        os.chmod(staging_dir, 0o755)
    except OSError as exc:
        raise PackagingError(
            "AGY002",
            f"Não foi possível preparar diretório temporário de staging em '{parent_dir}': {exc}",
            file=str(parent_dir),
            exit_code=2,
        ) from exc

    promoted = False
    backup_dir: Optional[Path] = None
    validation_summary: Optional[Dict[str, Any]] = None
    try:
        shutil.copy2(manifest_src, staging_dir / "plugin.json")

        bundle_agents_dir = staging_dir / "agents"
        bundle_agents_dir.mkdir(parents=True, exist_ok=True)
        for agent_path in agent_files:
            shutil.copy2(agent_path, bundle_agents_dir / agent_path.name)

        shutil.copytree(
            skills_src,
            staging_dir / "skills",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
        )
        assets_src = plugin_root / "assets"
        if assets_src.is_dir():
            shutil.copytree(
                assets_src,
                staging_dir / "assets",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
            )
        shutil.copy2(readme_src, staging_dir / "README.md")

        # Pós-validação completa no staging ANTES de tocar no dest_dir
        validation_summary = _validate_staged_bundle(plugin_root, staging_dir)

        # Troca atômica no mesmo filesystem com backup temporário e rollback
        if dest_dir.exists() or dest_dir.is_symlink():
            backup_dir = (
                parent_dir
                / f".{dest_dir.name}.backup-{os.getpid()}-{secrets.token_hex(6)}"
            )
            while backup_dir.exists() or backup_dir.is_symlink():
                backup_dir = (
                    parent_dir
                    / f".{dest_dir.name}.backup-{os.getpid()}-{secrets.token_hex(6)}"
                )
            os.replace(dest_dir, backup_dir)
            try:
                os.replace(staging_dir, dest_dir)
                promoted = True
            except BaseException:
                if not (dest_dir.exists() or dest_dir.is_symlink()) and (
                    backup_dir.exists() or backup_dir.is_symlink()
                ):
                    os.replace(backup_dir, dest_dir)
                    backup_dir = None
                raise
        else:
            os.replace(staging_dir, dest_dir)
            promoted = True
    except PackagingError:
        raise
    except OSError as exc:
        raise PackagingError(
            "AGY002",
            f"Falha de I/O durante exportação atômica do bundle em '{dest_dir}': {exc}",
            file=str(dest_dir),
            exit_code=2,
        ) from exc
    finally:
        if not promoted and (staging_dir.exists() or staging_dir.is_symlink()):
            _remove_path(staging_dir)
        if promoted and backup_dir is not None and (
            backup_dir.exists() or backup_dir.is_symlink()
        ):
            _remove_path(backup_dir)

    agent_count = (
        int(validation_summary["agent_count"])
        if isinstance(validation_summary, dict) and "agent_count" in validation_summary
        else len(agent_files)
    )
    skill_count = (
        int(validation_summary["skill_count"])
        if isinstance(validation_summary, dict) and "skill_count" in validation_summary
        else len(_list_skill_dirs(dest_dir / "skills"))
    )

    return {
        "status": "ok",
        "action": "export-bundle",
        "plugin": str(manifest_data.get("name", PLUGIN_NAME)),
        "version": str(manifest_data.get("version", "")),
        "dest_dir": str(dest_dir),
        "agent_count": agent_count,
        "skill_count": skill_count,
        "forbidden_antigravity_tools_found": 0,
    }


def check_installed(
    plugin_root: Path,
    dest_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Audita um bundle Antigravity instalado contra o repositório fonte."""
    plugin_root = Path(plugin_root)
    target_dest = Path(dest_dir) if dest_dir is not None else DEFAULT_ANTIGRAVITY_DEST

    if not target_dest.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório de destino instalado inexistente ou inválido: {target_dest}",
            file=str(target_dest),
            exit_code=2,
        )

    audit = _audit_bundle_directory(plugin_root, target_dest)
    checked = audit["checked"]
    return {
        "status": audit["status"],
        "action": "check-installed",
        "plugin": audit["plugin"],
        "version": audit["version"],
        "dest_dir": str(target_dest),
        "checked": checked,
        "agent_count": checked["agent_count"],
        "skill_count": checked["skill_count"],
        "mismatched_files": checked["mismatched_files"],
        "forbidden_antigravity_tools_found": checked[
            "forbidden_antigravity_tools_found"
        ],
        "errors": audit["errors"],
    }


def install_bundle(
    plugin_root: Path,
    marketplace_root: Optional[Path] = None,
    dest_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Executa sync_agents, run_check e export_bundle(force=True) atômico em sequência."""
    plugin_root = Path(plugin_root)
    resolved_marketplace_root = (
        Path(marketplace_root) if marketplace_root is not None else plugin_root.parent
    )
    target_dest = Path(dest_dir) if dest_dir is not None else DEFAULT_ANTIGRAVITY_DEST

    if not plugin_root.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório raiz do plugin inexistente: {plugin_root}",
            file=str(plugin_root),
            exit_code=2,
        )
    if not resolved_marketplace_root.is_dir():
        raise PackagingError(
            "AGY002",
            f"Diretório raiz do marketplace inexistente: {resolved_marketplace_root}",
            file=str(resolved_marketplace_root),
            exit_code=2,
        )

    sync_agents(plugin_root)

    check_report = run_check(plugin_root, resolved_marketplace_root)
    if check_report["status"] != "ok":
        return {
            "status": "error",
            "action": "install",
            "plugin": check_report["plugin"],
            "version": check_report["version"],
            "dest_dir": str(target_dest),
            "steps": {
                "sync_agents": "ok",
                "check": "error",
                "export_bundle": "skipped",
            },
            "agent_count": check_report["checked"]["agent_count"],
            "skill_count": len(_list_skill_dirs(plugin_root / "skills")),
            "forbidden_antigravity_tools_found": check_report["checked"][
                "forbidden_antigravity_tools_found"
            ],
            "errors": check_report["errors"],
        }

    export_result = export_bundle(plugin_root, target_dest, force=True)
    return {
        "status": "ok",
        "action": "install",
        "plugin": export_result["plugin"],
        "version": export_result["version"],
        "dest_dir": export_result["dest_dir"],
        "steps": {
            "sync_agents": "ok",
            "check": "ok",
            "export_bundle": "ok",
        },
        "agent_count": export_result["agent_count"],
        "skill_count": export_result["skill_count"],
        "forbidden_antigravity_tools_found": export_result[
            "forbidden_antigravity_tools_found"
        ],
        "errors": [],
    }


def _load_json_object(
    path: Path, rel_label: str, errors: List[Dict[str, str]]
) -> Optional[Dict[str, Any]]:
    """Carrega um arquivo JSON garantindo objeto raiz; registra PKG001 em falha."""
    if not path.is_file():
        errors.append(
            {
                "code": "PKG001",
                "file": rel_label,
                "message": f"Manifesto JSON ausente: {rel_label}",
            }
        )
        return None
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(
            {
                "code": "PKG001",
                "file": rel_label,
                "message": f"Manifesto JSON inválido sintaticamente: {exc}",
            }
        )
        return None
    if not isinstance(data, dict):
        errors.append(
            {
                "code": "PKG001",
                "file": rel_label,
                "message": "Raiz do manifesto JSON deve ser um objeto.",
            }
        )
        return None
    return data


def _validate_logo_field(
    logo_value: Any,
    plugin_root: Optional[Path] = None,
) -> Optional[str]:
    """Valida caminho relativo do campo 'logo' e existência do arquivo na fonte."""
    if not isinstance(logo_value, str) or not logo_value.strip():
        return "Campo 'logo' deve ser uma string não vazia com caminho relativo ao plugin."
    cleaned = logo_value.strip()
    if "://" in cleaned or cleaned.startswith("/") or ".." in Path(cleaned).parts:
        return f"Campo 'logo' deve ser um caminho relativo seguro dentro do plugin: {cleaned!r}."
    if not cleaned.lower().endswith(VALID_LOGO_SUFFIXES):
        return (
            f"Campo 'logo' deve apontar para imagem ({', '.join(VALID_LOGO_SUFFIXES)}): "
            f"{cleaned!r}."
        )
    if plugin_root is not None and not (plugin_root / cleaned).is_file():
        return f"Arquivo referenciado em 'logo' não encontrado em '{cleaned}'."
    return None


def _check_host_manifest_rules(
    plugin_manifests: Dict[str, Dict[str, Any]],
    errors: List[Dict[str, str]],
    plugin_root: Optional[Path] = None,
) -> None:
    """Valida regras específicas de host nos manifests do plugin (PKG003)."""
    for host in ("claude", "cursor", "antigravity"):
        data = plugin_manifests.get(host)
        if data is None:
            continue
        rel_label = PLUGIN_MANIFEST_RELPATHS[host]
        for forbidden_key in ("agents", "skills"):
            if forbidden_key in data:
                errors.append(
                    {
                        "code": "PKG003",
                        "file": rel_label,
                        "message": (
                            f"Campo proibido '{forbidden_key}' presente no manifesto "
                            f"do host {host}."
                        ),
                    }
                )

    antigravity_data = plugin_manifests.get("antigravity")
    if antigravity_data is not None:
        rel_label = PLUGIN_MANIFEST_RELPATHS["antigravity"]
        display_name = antigravity_data.get("displayName")
        if not isinstance(display_name, str) or not display_name.strip():
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Campo obrigatório 'displayName' ausente ou vazio em "
                        ".antigravity-plugin/plugin.json."
                    ),
                }
            )
        repository = antigravity_data.get("repository")
        if not isinstance(repository, str) or not repository.strip():
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Campo obrigatório 'repository' ausente ou vazio em "
                        ".antigravity-plugin/plugin.json."
                    ),
                }
            )

    for logo_host in ("antigravity", "cursor", "grok"):
        host_data = plugin_manifests.get(logo_host)
        if host_data is None:
            continue
        if "logo" not in host_data:
            errors.append(
                {
                    "code": "PKG003",
                    "file": PLUGIN_MANIFEST_RELPATHS[logo_host],
                    "message": (
                        "Campo obrigatório 'logo' ausente em "
                        f"{PLUGIN_MANIFEST_RELPATHS[logo_host]}."
                    ),
                }
            )
            continue
        logo_error = _validate_logo_field(host_data.get("logo"), plugin_root)
        if logo_error is not None:
            errors.append(
                {
                    "code": "PKG003",
                    "file": PLUGIN_MANIFEST_RELPATHS[logo_host],
                    "message": logo_error,
                }
            )

    copilot_data = plugin_manifests.get("copilot")
    if copilot_data is not None:
        rel_label = PLUGIN_MANIFEST_RELPATHS["copilot"]
        if copilot_data.get("agents") != "copilot-agents/":
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Manifesto Copilot deve declarar '\"agents\": \"copilot-agents/\"', "
                        f"obtido {copilot_data.get('agents')!r}."
                    ),
                }
            )
        if copilot_data.get("skills") != ["skills/"]:
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Manifesto Copilot deve declarar '\"skills\": [\"skills/\"]', "
                        f"obtido {copilot_data.get('skills')!r}."
                    ),
                }
            )

    grok_data = plugin_manifests.get("grok")
    if grok_data is not None:
        rel_label = PLUGIN_MANIFEST_RELPATHS["grok"]
        if grok_data.get("agents") != "agents/":
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Manifesto Grok deve declarar '\"agents\": \"agents/\"', "
                        f"obtido {grok_data.get('agents')!r}."
                    ),
                }
            )
        if grok_data.get("skills") != ["skills/"]:
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        "Manifesto Grok deve declarar '\"skills\": [\"skills/\"]', "
                        f"obtido {grok_data.get('skills')!r}."
                    ),
                }
            )


def _check_metadata_drift(
    plugin_manifests: Dict[str, Dict[str, Any]],
    marketplace_manifests: Dict[str, Dict[str, Any]],
    opencode_data: Optional[Dict[str, Any]],
    errors: List[Dict[str, str]],
    plugin_root: Optional[Path] = None,
) -> Tuple[str, str]:
    """Valida sincronização de metadados comuns entre todos os manifests (PKG002)."""
    reference_host: Optional[str] = None
    for candidate in ("claude", "cursor", "copilot", "antigravity", "grok"):
        if candidate in plugin_manifests:
            reference_host = candidate
            break

    if reference_host is None:
        return PLUGIN_NAME, ""

    ref_data = plugin_manifests[reference_host]
    ref_label = PLUGIN_MANIFEST_RELPATHS[reference_host]
    ref_name = str(ref_data.get("name", PLUGIN_NAME))
    ref_version = str(ref_data.get("version", ""))

    if ref_data.get("name") != PLUGIN_NAME:
        errors.append(
            {
                "code": "PKG002",
                "file": ref_label,
                "message": (
                    f"Campo 'name' esperado '{PLUGIN_NAME}', obtido {ref_data.get('name')!r}."
                ),
            }
        )

    for host, rel_label in PLUGIN_MANIFEST_RELPATHS.items():
        data = plugin_manifests.get(host)
        if data is None or host == reference_host:
            continue
        for field in COMMON_PLUGIN_FIELDS:
            if data.get(field) != ref_data.get(field):
                errors.append(
                    {
                        "code": "PKG002",
                        "file": rel_label,
                        "message": (
                            f"Drift no campo '{field}' entre {rel_label} e {ref_label}."
                        ),
                    }
                )

    # Verifica sincronização de repository entre Claude e Antigravity
    claude_data = plugin_manifests.get("claude")
    antigravity_data = plugin_manifests.get("antigravity")
    if (
        claude_data is not None
        and antigravity_data is not None
        and "repository" in claude_data
        and "repository" in antigravity_data
        and antigravity_data.get("repository") != claude_data.get("repository")
    ):
        errors.append(
            {
                "code": "PKG002",
                "file": PLUGIN_MANIFEST_RELPATHS["antigravity"],
                "message": (
                    "Drift no campo 'repository' entre .antigravity-plugin/plugin.json "
                    "e .claude-plugin/plugin.json."
                ),
            }
        )

    # Valida apenas nome do marketplace e entrada sdd-builder-plugin nos 4 manifests do marketplace
    expected_source: Optional[str] = None
    expected_category: Optional[str] = None
    for rel_label, expected_mkt_name in MARKETPLACE_MANIFEST_EXPECTED_NAMES.items():
        mkt_data = marketplace_manifests.get(rel_label)
        if mkt_data is None:
            continue

        actual_mkt_name = mkt_data.get("name")
        if actual_mkt_name != expected_mkt_name:
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": (
                        f"Nome do marketplace esperado '{expected_mkt_name}', "
                        f"obtido {actual_mkt_name!r}."
                    ),
                }
            )

        plugins_list = mkt_data.get("plugins")
        if not isinstance(plugins_list, list):
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": "Campo 'plugins' ausente ou não é uma lista no marketplace.",
                }
            )
            continue

        matching_entries = [
            entry
            for entry in plugins_list
            if isinstance(entry, dict) and entry.get("name") == PLUGIN_NAME
        ]
        if len(matching_entries) != 1:
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": (
                        f"Esperada exatamente 1 entrada '{PLUGIN_NAME}' no marketplace, "
                        f"encontradas {len(matching_entries)}."
                    ),
                }
            )
            continue

        entry = matching_entries[0]
        for field in ("name", "version", "description", "keywords"):
            if entry.get(field) != ref_data.get(field):
                errors.append(
                    {
                        "code": "PKG002",
                        "file": rel_label,
                        "message": (
                            f"Drift no campo '{field}' da entrada '{PLUGIN_NAME}' "
                            f"em {rel_label} em relação a {ref_label}."
                        ),
                    }
                )

        logo_error = _validate_logo_field(entry.get("logo"), plugin_root)
        if logo_error is not None:
            errors.append(
                {
                    "code": "PKG003",
                    "file": rel_label,
                    "message": (
                        f"Entrada '{PLUGIN_NAME}' em {rel_label}: {logo_error}"
                    ),
                }
            )

        source_val = entry.get("source")
        if not isinstance(source_val, str) or not source_val.strip():
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": f"Campo 'source' ausente ou inválido na entrada '{PLUGIN_NAME}'.",
                }
            )
        elif expected_source is None:
            expected_source = source_val
        elif source_val != expected_source:
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": (
                        f"Drift no campo 'source' da entrada '{PLUGIN_NAME}' "
                        f"(esperado {expected_source!r}, obtido {source_val!r})."
                    ),
                }
            )

        category_val = entry.get("category")
        if not isinstance(category_val, str) or not category_val.strip():
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": f"Campo 'category' ausente ou inválido na entrada '{PLUGIN_NAME}'.",
                }
            )
        elif expected_category is None:
            expected_category = category_val
        elif category_val != expected_category:
            errors.append(
                {
                    "code": "PKG002",
                    "file": rel_label,
                    "message": (
                        f"Drift no campo 'category' da entrada '{PLUGIN_NAME}' "
                        f"(esperado {expected_category!r}, obtido {category_val!r})."
                    ),
                }
            )

    if opencode_data is not None:
        if opencode_data.get("version") != ref_data.get("version"):
            errors.append(
                {
                    "code": "PKG002",
                    "file": OPENCODE_PACKAGE_RELPATH,
                    "message": (
                        f"Drift de versão em {OPENCODE_PACKAGE_RELPATH}: "
                        f"esperado {ref_data.get('version')!r}, "
                        f"obtido {opencode_data.get('version')!r}."
                    ),
                }
            )

    return ref_name, ref_version


def _validate_claude_agent(
    path: Path, rel_label: str, errors: List[Dict[str, str]]
) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Valida agente canônico em agents/sdd-*.md (PKG006) e retorna (fm, body)."""
    slug = path.stem
    try:
        content = _read_utf8_exact(path)
        raw_fm, body = _split_frontmatter(content)
        fm = _parse_frontmatter_mapping(raw_fm)
    except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Frontmatter inválido em agente canônico: {exc}",
            }
        )
        return None, None

    if fm.get("name") != slug:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Campo 'name' deve ser '{slug}', obtido {fm.get('name')!r}.",
            }
        )
    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'description' ausente ou vazio.",
            }
        )
    if fm.get("model") != "inherit":
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Campo 'model' deve ser 'inherit', obtido {fm.get('model')!r}.",
            }
        )
    tools = fm.get("tools")
    if not isinstance(tools, list) or not tools or not all(
        isinstance(t, str) and t.strip() for t in tools
    ):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'tools' deve ser uma lista não vazia de strings.",
            }
        )
    skills = fm.get("skills")
    if not isinstance(skills, list) or not skills or not all(
        isinstance(s, str) and s.strip() for s in skills
    ):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'skills' deve ser uma lista não vazia de strings.",
            }
        )

    return fm, body


def _validate_copilot_agent(
    path: Path,
    slug: str,
    rel_label: str,
    canonical_fm: Optional[Dict[str, Any]],
    canonical_body: Optional[str],
    errors: List[Dict[str, str]],
) -> None:
    """Valida agente Copilot em copilot-agents/sdd-*.agent.md (PKG005/PKG006)."""
    try:
        content = _read_utf8_exact(path)
        raw_fm, body = _split_frontmatter(content)
    except (OSError, UnicodeDecodeError, FrontmatterError) as exc:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Frontmatter ausente ou malformado: {exc}",
            }
        )
        return

    if canonical_body is not None and body != canonical_body:
        errors.append(
            {
                "code": "PKG005",
                "file": rel_label,
                "message": (
                    f"Corpo Markdown de {rel_label} diverge byte-a-byte de agents/{slug}.md."
                ),
            }
        )

    try:
        fm = _parse_frontmatter_mapping(raw_fm)
    except FrontmatterError as exc:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Frontmatter YAML inválido: {exc}",
            }
        )
        return

    if fm.get("name") != slug:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": f"Campo 'name' deve ser '{slug}', obtido {fm.get('name')!r}.",
            }
        )

    desc = fm.get("description")
    if not isinstance(desc, str) or not desc.strip():
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'description' ausente ou vazio.",
            }
        )
    elif canonical_fm is not None and desc != canonical_fm.get("description"):
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Campo 'description' diverge do agente canônico em agents/.",
            }
        )

    raw_tools = _extract_raw_inline_value(raw_fm, "tools")
    tools_valid = False
    if raw_tools is not None and raw_tools.startswith("["):
        try:
            parsed_tools = json.loads(raw_tools)
            if (
                isinstance(parsed_tools, list)
                and len(parsed_tools) > 0
                and all(
                    isinstance(t, str) and t.strip() != "" and t == t.lower()
                    for t in parsed_tools
                )
            ):
                tools_valid = True
        except json.JSONDecodeError:
            tools_valid = False

    if not tools_valid:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": (
                    "Campo 'tools' no agente Copilot deve ser um array JSON não vazio "
                    "de strings minúsculas."
                ),
            }
        )

    if "model" in fm:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Agente Copilot não deve declarar campo 'model'.",
            }
        )
    if "skills" in fm:
        errors.append(
            {
                "code": "PKG006",
                "file": rel_label,
                "message": "Agente Copilot não deve declarar campo 'skills'.",
            }
        )


def run_check(
    plugin_root: Path,
    marketplace_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """Executa todas as validações determinísticas de empacotamento multi-host."""
    plugin_root = Path(plugin_root)
    resolved_marketplace_root = (
        Path(marketplace_root) if marketplace_root is not None else plugin_root.parent
    )

    errors: List[Dict[str, str]] = []

    # 1. Carrega manifests JSON (PKG001)
    plugin_manifests: Dict[str, Dict[str, Any]] = {}
    for host, rel_label in PLUGIN_MANIFEST_RELPATHS.items():
        data = _load_json_object(plugin_root / rel_label, rel_label, errors)
        if data is not None:
            plugin_manifests[host] = data

    marketplace_manifests: Dict[str, Dict[str, Any]] = {}
    for rel_label in MARKETPLACE_MANIFEST_EXPECTED_NAMES:
        data = _load_json_object(resolved_marketplace_root / rel_label, rel_label, errors)
        if data is not None:
            marketplace_manifests[rel_label] = data

    opencode_data = _load_json_object(
        plugin_root / OPENCODE_PACKAGE_RELPATH, OPENCODE_PACKAGE_RELPATH, errors
    )

    # 2. Regras específicas de host (PKG003)
    _check_host_manifest_rules(plugin_manifests, errors, plugin_root=plugin_root)

    # 3. Drift de metadados comuns (PKG002)
    plugin_name, plugin_version = _check_metadata_drift(
        plugin_manifests,
        marketplace_manifests,
        opencode_data,
        errors,
        plugin_root=plugin_root,
    )

    # 4. Contagem e conjunto de agentes (PKG004)
    claude_dir = plugin_root / "agents"
    copilot_dir = plugin_root / "copilot-agents"
    antigravity_dir = plugin_root / "antigravity-agents"

    claude_files: Dict[str, Path] = (
        {p.stem: p for p in sorted(claude_dir.glob("sdd-*.md"))}
        if claude_dir.is_dir()
        else {}
    )
    copilot_files: Dict[str, Path] = (
        {
            p.name[: -len(".agent.md")]: p
            for p in sorted(copilot_dir.glob("sdd-*.agent.md"))
        }
        if copilot_dir.is_dir()
        else {}
    )
    antigravity_files: Dict[str, Path] = (
        {p.stem: p for p in sorted(antigravity_dir.glob("sdd-*.md"))}
        if antigravity_dir.is_dir()
        else {}
    )

    for folder_label, slug_map in (
        ("agents/", claude_files),
        ("copilot-agents/", copilot_files),
        ("antigravity-agents/", antigravity_files),
    ):
        if len(slug_map) != EXPECTED_AGENT_COUNT:
            errors.append(
                {
                    "code": "PKG004",
                    "file": folder_label,
                    "message": (
                        f"Esperados {EXPECTED_AGENT_COUNT} agentes em {folder_label}, "
                        f"encontrados {len(slug_map)}."
                    ),
                }
            )

    claude_slugs: Set[str] = set(claude_files.keys())
    copilot_slugs: Set[str] = set(copilot_files.keys())
    antigravity_slugs: Set[str] = set(antigravity_files.keys())

    missing_coordinators = sorted(COORDINATOR_SLUGS - claude_slugs)
    if missing_coordinators:
        errors.append(
            {
                "code": "PKG004",
                "file": "agents/",
                "message": f"Coordenadores ausentes em agents/: {missing_coordinators}",
            }
        )

    if copilot_slugs != claude_slugs:
        missing = sorted(claude_slugs - copilot_slugs)
        extra = sorted(copilot_slugs - claude_slugs)
        errors.append(
            {
                "code": "PKG004",
                "file": "copilot-agents/",
                "message": (
                    "Conjunto de agentes em copilot-agents/ diverge de agents/ "
                    f"(faltantes: {missing}, extras: {extra})."
                ),
            }
        )

    if antigravity_slugs != claude_slugs:
        missing = sorted(claude_slugs - antigravity_slugs)
        extra = sorted(antigravity_slugs - claude_slugs)
        errors.append(
            {
                "code": "PKG004",
                "file": "antigravity-agents/",
                "message": (
                    "Conjunto de agentes em antigravity-agents/ diverge de agents/ "
                    f"(faltantes: {missing}, extras: {extra})."
                ),
            }
        )

    # 5, 6 e 7. Validação de frontmatter (PKG006), corpo byte-a-byte (PKG005) e ferramentas proibidas (AGY001)
    canonical_parsed: Dict[str, Tuple[Optional[Dict[str, Any]], Optional[str]]] = {}
    for slug in sorted(claude_files.keys()):
        path = claude_files[slug]
        canonical_parsed[slug] = _validate_claude_agent(
            path, f"agents/{path.name}", errors
        )

    for slug in sorted(copilot_files.keys()):
        path = copilot_files[slug]
        can_fm, can_body = canonical_parsed.get(slug, (None, None))
        _validate_copilot_agent(
            path, slug, f"copilot-agents/{path.name}", can_fm, can_body, errors
        )

    forbidden_tools_found = 0
    for slug in sorted(antigravity_files.keys()):
        path = antigravity_files[slug]
        rel_label = f"antigravity-agents/{path.name}"
        can_fm, can_body = canonical_parsed.get(slug, (None, None))

        # Checa paridade byte-a-byte do corpo Markdown (PKG005)
        try:
            content = _read_utf8_exact(path)
            _, agy_body = _split_frontmatter(content)
            if can_body is not None and agy_body != can_body:
                errors.append(
                    {
                        "code": "PKG005",
                        "file": rel_label,
                        "message": (
                            f"Corpo Markdown de {rel_label} diverge byte-a-byte "
                            f"de agents/{slug}.md."
                        ),
                    }
                )
        except (OSError, UnicodeDecodeError, FrontmatterError):
            # Será reportado por _validate_antigravity_agent_file como PKG006
            pass

        agy_errors, found_count = _validate_antigravity_agent_file(
            path, rel_label, canonical_fm=can_fm
        )
        forbidden_tools_found += found_count
        errors.extend(agy_errors)

    return {
        "status": "ok" if not errors else "error",
        "plugin": plugin_name,
        "version": plugin_version,
        "checked": {
            "plugin_manifests": len(plugin_manifests),
            "marketplace_manifests": len(marketplace_manifests),
            "opencode_package": opencode_data is not None,
            "agent_count": len(claude_files),
            "hosts": list(HOST_NAMES),
            "forbidden_antigravity_tools_found": forbidden_tools_found,
        },
        "errors": errors,
    }


class _PackagingArgumentParser(argparse.ArgumentParser):
    """ArgumentParser que converte erros de invocação CLI em PackagingError(AGY002)."""

    def error(self, message: str) -> None:
        raise PackagingError(
            "AGY002",
            message,
            file="",
            exit_code=2,
        )


def _build_argument_parser() -> argparse.ArgumentParser:
    default_plugin_root = Path(__file__).resolve().parent.parent
    parser = _PackagingArgumentParser(
        prog="antigravity_packaging.py",
        description=(
            "Utilitário CLI determinístico para sincronização de perfis, exportação "
            "atômica de bundle, auditoria de instalação e validação multi-host do "
            "sdd-builder (Antigravity)."
        ),
    )

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--sync-agents",
        action="store_true",
        help="Regenera os 13 perfis em antigravity-agents/sdd-*.md a partir de agents/.",
    )
    mode.add_argument(
        "--export-bundle",
        metavar="DEST_DIR",
        type=Path,
        help="Exporta atomicamente bundle Antigravity em DEST_DIR.",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="Executa todas as validações determinísticas multi-host.",
    )
    mode.add_argument(
        "--check-installed",
        nargs="?",
        const=_DEFAULT_DEST_SENTINEL,
        default=None,
        metavar="DEST_DIR",
        type=Path,
        help=(
            "Audita o bundle Antigravity instalado em DEST_DIR "
            f"(padrão: {DEFAULT_ANTIGRAVITY_DEST})."
        ),
    )
    mode.add_argument(
        "--install",
        nargs="?",
        const=_DEFAULT_DEST_SENTINEL,
        default=None,
        metavar="DEST_DIR",
        type=Path,
        help=(
            "Executa sync-agents, check e exportação atômica em DEST_DIR "
            f"(padrão: {DEFAULT_ANTIGRAVITY_DEST})."
        ),
    )

    parser.add_argument(
        "--force",
        action="store_true",
        help="Permite sobrescrever DEST_DIR existente em --export-bundle.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emite saída estruturada em formato JSON.",
    )
    parser.add_argument(
        "--plugin-root",
        type=Path,
        default=default_plugin_root,
        help=f"Diretório raiz do plugin (padrão: {default_plugin_root}).",
    )
    parser.add_argument(
        "--marketplace-root",
        type=Path,
        default=None,
        help="Diretório raiz do marketplace (padrão: diretório pai de --plugin-root).",
    )
    return parser


def _emit_error(exc: PackagingError, as_json: bool) -> int:
    if as_json:
        payload = {
            "status": "error",
            "plugin": PLUGIN_NAME,
            "errors": [exc.to_error_dict()],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        location = f" ({exc.file})" if exc.file else ""
        print(f"[{exc.code}]{location}: {exc.message}", file=sys.stderr)
    return exc.exit_code


def main(argv: Optional[Sequence[str]] = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    want_json = "--json" in raw_argv

    try:
        parser = _build_argument_parser()
        args = parser.parse_args(argv)
        want_json = bool(args.json)

        plugin_root: Path = args.plugin_root
        marketplace_root: Path = (
            args.marketplace_root
            if args.marketplace_root is not None
            else plugin_root.parent
        )

        if args.sync_agents:
            result = sync_agents(plugin_root)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(
                    f"OK: {result['agents_synced']} perfis sincronizados em "
                    f"{plugin_root / 'antigravity-agents'}."
                )
            return 0

        if args.export_bundle is not None:
            result = export_bundle(plugin_root, args.export_bundle, force=args.force)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                print(
                    f"OK: Bundle Antigravity exportado em {result['dest_dir']} "
                    f"({result['agent_count']} agentes)."
                )
            return 0

        if args.check:
            if not plugin_root.is_dir():
                raise PackagingError(
                    "AGY002",
                    f"Diretório raiz do plugin inexistente: {plugin_root}",
                    file=str(plugin_root),
                    exit_code=2,
                )
            if not marketplace_root.is_dir():
                raise PackagingError(
                    "AGY002",
                    f"Diretório raiz do marketplace inexistente: {marketplace_root}",
                    file=str(marketplace_root),
                    exit_code=2,
                )

            report = run_check(plugin_root, marketplace_root)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                if report["status"] == "ok":
                    checked = report["checked"]
                    print(
                        f"OK: {report['plugin']} v{report['version']} "
                        f"(manifests={checked['plugin_manifests']}/{checked['marketplace_manifests']}, "
                        f"agents={checked['agent_count']}, "
                        f"forbidden_tools={checked['forbidden_antigravity_tools_found']})."
                    )
                else:
                    for err in report["errors"]:
                        print(
                            f"[{err['code']}] {err['file']}: {err['message']}",
                            file=sys.stderr,
                        )
            return 0 if report["status"] == "ok" else 1

        if args.check_installed is not None:
            target_dest = (
                DEFAULT_ANTIGRAVITY_DEST
                if args.check_installed is _DEFAULT_DEST_SENTINEL
                else args.check_installed
            )
            report = check_installed(plugin_root, target_dest)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                if report["status"] == "ok":
                    checked = report["checked"]
                    print(
                        f"OK: Instalação Antigravity íntegra em {report['dest_dir']} "
                        f"({report['plugin']} v{report['version']}, "
                        f"agents={checked['agent_count']}, "
                        f"skills={checked['skill_count']}, "
                        f"forbidden_tools={checked['forbidden_antigravity_tools_found']})."
                    )
                else:
                    for err in report["errors"]:
                        print(
                            f"[{err['code']}] {err['file']}: {err['message']}",
                            file=sys.stderr,
                        )
            return 0 if report["status"] == "ok" else 1

        if args.install is not None:
            target_dest = (
                DEFAULT_ANTIGRAVITY_DEST
                if args.install is _DEFAULT_DEST_SENTINEL
                else args.install
            )
            result = install_bundle(plugin_root, marketplace_root, target_dest)
            if args.json:
                print(json.dumps(result, ensure_ascii=False, indent=2))
            else:
                if result["status"] == "ok":
                    print(
                        f"OK: Bundle Antigravity instalado em {result['dest_dir']} "
                        f"({result['plugin']} v{result['version']}, "
                        f"agents={result['agent_count']}, "
                        f"skills={result['skill_count']})."
                    )
                else:
                    for err in result["errors"]:
                        print(
                            f"[{err['code']}] {err['file']}: {err['message']}",
                            file=sys.stderr,
                        )
            return 0 if result["status"] == "ok" else 1
    except PackagingError as exc:
        return _emit_error(exc, as_json=want_json)

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
