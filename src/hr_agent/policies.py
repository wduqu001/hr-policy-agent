"""Load policy files and split them into citable sections."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Section:
    id: str
    code: str
    policy: str
    version: str
    effective: str
    heading: str
    text: str

    @property
    def citation(self) -> str:
        return f"{self.code} v{self.version}, {self.heading}"


def _parse(raw: str, name: str) -> tuple[dict[str, str], str]:
    parts = raw.split("---\n", 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError(f"{name}: missing front matter")
    meta = dict(line.split(": ", 1) for line in parts[1].strip().splitlines())
    missing = {"code", "title", "version", "effective", "status"} - meta.keys()
    if missing:
        raise ValueError(f"{name}: missing {', '.join(sorted(missing))}")
    return meta, parts[2]


def load_sections(folder: Path) -> list[Section]:
    """Return sections of policies in force. Any other status is never indexed."""
    sections: list[Section] = []
    seen: dict[str, str] = {}
    for path in sorted(folder.glob("*.md")):
        meta, body = _parse(path.read_text(encoding="utf-8"), path.name)
        if meta["status"] != "vigente":
            continue
        code = meta["code"]
        if code in seen:
            raise ValueError(f"{code} is in force in both {seen[code]} and {path.name}")
        seen[code] = path.name
        for number, block in enumerate(body.split("## ")[1:], start=1):
            heading, _, text = block.partition("\n")
            sections.append(
                Section(
                    id=f"{code}#{number}",
                    code=code,
                    policy=meta["title"],
                    version=meta["version"],
                    effective=meta["effective"],
                    heading=heading.strip(),
                    text=text.strip(),
                )
            )
    if not sections:
        raise ValueError(f"no policy in force found in {folder}")
    return sections
