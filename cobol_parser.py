#!/usr/bin/env python3
"""
CobDependency - Backend Parser for COBOL Dependency Analysis

This module provides static analysis of COBOL source code to identify:
- CALL statements and program invocations
- Copybook inclusions and expansions
- Dependency relationships between programs
- Circular dependencies
- Orphan programs (programs not called by others)
"""

import re
import os
from collections import defaultdict, deque

class CobolParser:
    """Parser for COBOL source code to extract dependency information."""

    def __init__(self, source_code: str):
        self.source_code = source_code
        self.lines = source_code.split('\n')
        self.dependencies = defaultdict(set)  # program -> set of programs it calls
        self.reverse_deps = defaultdict(set)  # program -> set of programs that call it
        self.copybook_refs = defaultdict(list)  # program -> copybooks used
        self.programs = set()  # all program names found

    def parse(self) -> dict:
        """Parse the COBOL source code and extract all dependency information."""
        for i, line in enumerate(self.lines, 1):
            self._parse_call_statements(line, i)
            self._parse_copybook_statements(line, i)

        return {
            'dependencies': dict(self.dependencies),
            'reverse_dependencies': dict(self.reverse_deps),
            'copybook_references': dict(self.copybook_refs),
            'programs': list(self.programs)
        }

    def _parse_call_statements(self, line: str, line_num: int):
        """Parse CALL statements from a single line."""
        call_pattern = r'CALL\s+["\']?(\w+(?:-\w+)*)["\']?'
        matches = re.finditer(call_pattern, line, re.IGNORECASE)

        for match in matches:
            program_name = match.group(1).upper()
            if program_name and program_name not in ('COBOL', 'SQL', 'MVS', 'CICS'):
                self.programs.add(program_name)

    def _parse_copybook_statements(self, line: str, line_num: int):
        """Parse COPY statements from a single line."""
        include_pattern = r'INCLUDE\s+["\']?(\w+(?:-\w+)*)["\']?'
        matches = re.finditer(include_pattern, line, re.IGNORECASE)

        for match in matches:
            copybook_name = match.group(1).upper()
            if copybook_name:
                self.copybook_refs[copybook_name].append(line_num)

    def detect_circular_dependencies(self) -> list:
        """Detect circular dependencies using DFS algorithm."""
        visited = set()
        recursion_stack = set()
        cycles = []

        def dfs(node, path):
            visited.add(node)
            recursion_stack.add(node)
            path.append(node)

            for neighbor in self.dependencies.get(node, set()):
                if neighbor not in visited:
                    dfs(neighbor, path)
                elif neighbor in recursion_stack:
                    cycle_start = path.index(neighbor)
                    cycle = path[cycle_start:]
                    if cycle not in cycles:
                        cycles.append(cycle)

            path.pop()
            recursion_stack.remove(node)

        for program in self.programs:
            if program not in visited:
                dfs(program, [])

        return cycles

    def find_orphan_programs(self) -> list:
        """Find programs that are not called by any other program."""
        all_programs = self.programs
        called_programs = set()

        for deps in self.dependencies.values():
            called_programs.update(deps)

        orphans = all_programs - called_programs
        return list(orphans)

    def calculate_impact(self, target_program: str) -> dict:
        """Calculate the impact of changing a specific program."""
        affected = set()
        queue = deque([target_program])
        affected.add(target_program)

        while queue:
            current = queue.popleft()
            for dependent in self.reverse_deps.get(current, set()):
                if dependent not in affected:
                    affected.add(dependent)
                    queue.append(dependent)

        return {
            'target': target_program,
            'affected_programs': sorted(affected),
            'total_affected': len(affected) - 1
        }

class CopybookResolver:
    """Resolver for COBOL copybooks to expand INCLUDE statements."""

    def __init__(self, copybook_path: str, source_dir: str):
        self.copybook_path = copybook_path
        self.source_dir = source_dir
        self.content = {}
        self.expanded = {}

    def load_copybooks(self):
        """Load all copybooks from the source directory."""
        if os.path.isfile(self.copybook_path):
            with open(self.copybook_path, 'r', encoding='utf-8') as f:
                self.content[self.copybook_path] = f.read()
        elif os.path.isdir(self.copybook_path):
            for root, dirs, files in os.walk(self.copybook_path):
                for file in files:
                    if file.endswith('.copy') or file.endswith('.cpy'):
                        full_path = os.path.join(root, file)
                        relative_path = os.path.relpath(full_path, self.copybook_path)
                        with open(full_path, 'r', encoding='utf-8') as f:
                            self.content[relative_path] = f.read()

    def resolve(self, source_code: str, program_name: str) -> str:
        """Resolve INCLUDE copybook statements in source code."""
        result = source_code
        include_pattern = r'INCLUDE\s+["\']?(\w+(?:-\w+)*)["\']?'

        for match in re.finditer(include_pattern, result, re.IGNORECASE):
            copybook_name = match.group(1)
            if copybook_name in self.content:
                include_line_pattern = rf'^\s*INCLUDE\s+["\']?{re.escape(copybook_name)}["\']?\s*$'
                result = re.sub(include_line_pattern,
                              self.content[copybook_name] + '\n',
                              result, flags=re.MULTILINE | re.IGNORECASE)

        return result

def analyze_cobol_file(file_path: str) -> dict:
    """High-level function to analyze a COBOL file and return dependency data."""
    with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
        source_code = f.read()

    parser = CobolParser(source_code)
    result = parser.parse()

    cycles = parser.detect_circular_dependencies()
    result['circular_dependencies'] = cycles

    orphans = parser.find_orphan_programs()
    result['orphan_programs'] = orphans

    impact_results = {}
    for prog in list(parser.programs)[:5]:
        impact = parser.calculate_impact(prog)
        impact_results[prog] = impact
    result['impact_analysis'] = impact_results

    return result

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        result = analyze_cobol_file(file_path)
        import json
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python cobol_parser.py <cobol_file>")