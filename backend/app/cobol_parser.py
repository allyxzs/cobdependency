"""Parser estático de COBOL (subconjunto pragmático, sem compilador).

Reconhece PROGRAM-ID (inclusive programas aninhados no mesmo arquivo),
CALL literal, CALL identificador (com resolução por MOVE literal e por
cláusula VALUE, na ordem do fonte) e COPY [IN|OF biblioteca].

Comentários de coluna 7, comentários flutuantes ``*>`` e texto dentro de
literais não geram referências falsas.
"""
import re
from dataclasses import dataclass, field

_NAME = r"[A-Z0-9][A-Z0-9_-]*"
_PROGRAM_ID = re.compile(r"\bPROGRAM-ID\s*\.\s*(" + _NAME + r")", re.I)
_END_PROGRAM = re.compile(r"\bEND\s+PROGRAM\s+(" + _NAME + r")", re.I)
_CALL = re.compile(
    r"\bCALL\s+(?:([\'\"])(" + _NAME + r")\1|(" + _NAME + r")"
    r"(?:\s+(?:OF|IN)\s+(" + _NAME + r"))?)",
    re.I,
)
_COPY = re.compile(
    r"\bCOPY\s+(?:([\'\"])(" + _NAME + r")\1|(" + _NAME + r"))"
    r"(?:\s+(?:IN|OF)\s+(" + _NAME + r"))?",
    re.I,
)
_MOVE_LITERAL = re.compile(
    r"\bMOVE\s+([\'\"])(" + _NAME + r")\1\s+TO\s+"
    r"((?:" + _NAME + r"(?:\s+(?:OF|IN)\s+" + _NAME + r")?\s*)+)",
    re.I,
)
_MOVE_IDENT = re.compile(
    r"\bMOVE\s+(" + _NAME + r")(?:\s+(?:OF|IN)\s+" + _NAME + r")?\s+TO\s+"
    r"((?:" + _NAME + r"(?:\s+(?:OF|IN)\s+" + _NAME + r")?\s*)+)",
    re.I,
)
_VALUE = re.compile(
    r"^\s*\d{1,2}\s+(" + _NAME + r")\b[^.]*?\bVALUE\s+(?:IS\s+)?"
    r"([\'\"])(" + _NAME + r")\2",
    re.I,
)
_IDENT = re.compile(_NAME, re.I)
# Palavras que nunca são alvo de MOVE neste subconjunto.
_NOT_IDENT = {"TO", "OF", "IN", "USING", "ON", "NOT", "END-CALL", "END-MOVE"}


@dataclass
class ParsedProgram:
    name: str
    calls: list[dict] = field(default_factory=list)
    copybooks: list[dict] = field(default_factory=list)
    is_copybook_file: bool = False


def _string_spans(line: str) -> list[tuple[int, int]]:
    spans, quote, start = [], None, 0
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                if line[i + 1:i + 2] == quote:  # aspas escapadas dobradas
                    continue
                spans.append((start, i + 1))
                quote = None
        elif ch in "\'\"":
            quote, start = ch, i
    if quote:
        spans.append((start, len(line)))
    return spans


def _code_part(line: str) -> str:
    """Remove comentário flutuante *> fora de literais."""
    spans = _string_spans(line)
    idx = 0
    while True:
        idx = line.find("*>", idx)
        if idx == -1:
            return line
        if not any(s <= idx < e for s, e in spans):
            return line[:idx]
        idx += 2


def _inside_string(pos: int, spans: list[tuple[int, int]]) -> bool:
    return any(s < pos < e for s, e in spans)


def _targets(text: str) -> list[str]:
    out = []
    tokens = [t.upper() for t in _IDENT.findall(text)]
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in _NOT_IDENT:
            i += 2 if tok in ("OF", "IN") else 1
            continue
        out.append(tok)
        i += 1
    return out


class CobolParser:
    def parse_file(self, filename: str, source: str) -> list[ParsedProgram]:
        stem = filename.rsplit("/", 1)[-1].rsplit(".", 1)[0].upper()
        is_copybook = filename.lower().endswith((".cpy", ".copy"))
        programs: list[ParsedProgram] = []
        current: ParsedProgram | None = None
        # identificador -> (valor conhecido, origem) no programa corrente
        known: dict[str, tuple[str, str]] = {}

        def ensure() -> ParsedProgram:
            nonlocal current
            if current is None:
                current = ParsedProgram(stem, is_copybook_file=is_copybook)
                programs.append(current)
            return current

        for number, raw_line in enumerate(source.splitlines(), 1):
            line = self._clean_line(raw_line)
            if not line.strip():
                continue
            line = _code_part(line)
            spans = _string_spans(line)

            # Eventos da linha aplicados na ordem em que aparecem: um MOVE
            # depois do CALL não resolve o CALL, e programas aninhados na
            # mesma linha são atribuídos corretamente.
            events = []
            for kind, regex in (("program", _PROGRAM_ID), ("end", _END_PROGRAM),
                                ("value", _VALUE), ("move_lit", _MOVE_LITERAL),
                                ("move_id", _MOVE_IDENT), ("call", _CALL),
                                ("copy", _COPY)):
                for m in regex.finditer(line):
                    if not _inside_string(m.start(), spans):
                        events.append((m.start(), kind, m))
            for _, kind, m in sorted(events, key=lambda e: e[0]):
                if kind == "program":
                    current = ParsedProgram(m.group(1).upper())
                    programs.append(current)
                    known = {}
                elif kind == "end":
                    current = programs[-2] if len(programs) > 1 else None
                elif kind == "value":
                    known[m.group(1).upper()] = (m.group(3).upper(), "value")
                elif kind == "move_lit":
                    for tgt in _targets(m.group(3)):
                        known[tgt] = (m.group(2).upper(), "move")
                elif kind == "move_id":
                    src = m.group(1).upper()
                    for tgt in _targets(m.group(2)):
                        if src in known:
                            known[tgt] = (known[src][0], "move")
                        else:
                            known.pop(tgt, None)
                elif kind == "call":
                    prog = ensure()
                    if m.group(2):
                        prog.calls.append({
                            "caller": prog.name, "target": m.group(2).upper(),
                            "line": number, "kind": "static",
                            "raw": raw_line.strip(), "identifier": None,
                            "via": None})
                    else:
                        ident = m.group(3).upper()
                        hit = known.get(ident)
                        prog.calls.append({
                            "caller": prog.name,
                            "target": hit[0] if hit else None,
                            "line": number, "kind": "dynamic",
                            "raw": raw_line.strip(), "identifier": ident,
                            "via": hit[1] if hit else None})
                elif kind == "copy":
                    prog = ensure()
                    prog.copybooks.append({
                        "program": prog.name,
                        "copybook": (m.group(2) or m.group(3)).upper(),
                        "line": number,
                        "library": m.group(4).upper() if m.group(4) else None})
        if not programs:
            programs.append(ParsedProgram(stem, is_copybook_file=is_copybook))
        return programs

    def parse(self, filename: str, source: str) -> ParsedProgram:
        """Compatibilidade: primeiro programa do arquivo."""
        return self.parse_file(filename, source)[0]

    @staticmethod
    def _clean_line(line: str) -> str:
        # Formato fixo: colunas 1-6 sequência, coluna 7 indicador.
        if len(line) >= 7 and (line[:6].strip().isdigit() or line[:6].strip() == ""):
            indicator = line[6]
            if indicator in "*/":
                return ""
            if indicator in " Dd-":
                return line[7:]
        return line
