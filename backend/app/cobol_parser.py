import re
from dataclasses import dataclass

@dataclass
class ParsedProgram:
    name: str
    calls: list[dict]
    copybooks: list[dict]

_PROGRAM_ID = re.compile(r'PROGRAM-ID\.\s*([A-Z0-9-]+)', re.I)
_CALL = re.compile(r'\bCALL\s+(?:(?:"([A-Z0-9-]+)"|\'([A-Z0-9-]+)\')|([A-Z0-9-]+)|([A-Z0-9-]+)\s+OF\s+([A-Z0-9-]+))', re.I)
_COPY = re.compile(r'\bCOPY\s+([A-Z0-9-]+)(?:\s+(?:IN|OF)\s+([A-Z0-9-]+))?', re.I)
_STRING = re.compile(r'\b(?:MOVE|COMPUTE|STRING)\s+["\']([A-Z0-9-]+)["\']\s+TO\s+([A-Z0-9-]+)', re.I)

class CobolParser:
    def parse(self, filename: str, source: str) -> ParsedProgram:
        name_match = _PROGRAM_ID.search(source)
        name = name_match.group(1).upper() if name_match else filename.rsplit('/', 1)[-1].rsplit('.', 1)[0].upper()
        calls = []
        copies = []
        for number, raw_line in enumerate(source.splitlines(), 1):
            line = self._clean_line(raw_line)
            if not line: continue
            for match in _CALL.finditer(line):
                groups = match.groups()
                target = next((x for x in groups if x), None)
                dynamic = not (groups[0] or groups[1])
                calls.append({'caller': name, 'target': target.upper() if target and not dynamic else None, 'line': number, 'kind': 'dynamic' if dynamic else 'static', 'resolved': not dynamic, 'raw': raw_line.strip()})
            for match in _COPY.finditer(line):
                copies.append({'program': name, 'copybook': match.group(1).upper(), 'line': number})
        return ParsedProgram(name, calls, copies)

    @staticmethod
    def _clean_line(line: str) -> str:
        if len(line) >= 7 and line[6] == '*': return ''
        return line[7:] if len(line) >= 7 and line[:6].strip().isdigit() else line
