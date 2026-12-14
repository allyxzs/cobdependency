from app.analyzer import DependencyAnalyzer

A = DependencyAnalyzer()


def test_dependencies_cycles_orphans_and_impact():
    sources = {
        'A.cob': 'IDENTIFICATION DIVISION. PROGRAM-ID. A. PROCEDURE DIVISION. CALL "B". CALL X.',
        'B.cob': 'IDENTIFICATION DIVISION. PROGRAM-ID. B. PROCEDURE DIVISION. CALL "C".',
        'C.cob': 'IDENTIFICATION DIVISION. PROGRAM-ID. C. PROCEDURE DIVISION. CALL "A".',
        'ROOT.cob': 'IDENTIFICATION DIVISION. PROGRAM-ID. ROOT.',
    }
    result = A.analyze(sources)
    assert result.metrics['programs'] == 4
    assert any(set(c) == {'A', 'B', 'C'} for c in result.cycles)
    assert 'ROOT' in result.orphans
    assert len(result.unresolved_dynamic_calls) == 1
    impact = A.impact(result, 'C')
    assert impact.affected == ['A', 'B']
    assert impact.by_depth == {1: ['B'], 2: ['A']}


def test_copybook_file_is_not_a_program():
    result = A.analyze({'A.cob': 'PROGRAM-ID. A. COPY COMMON.',
                        'COMMON.cpy': '01 FIELD PIC X.'})
    assert result.programs == ['A']
    assert result.copybooks == ['COMMON']
    assert result.missing_copybooks == []
    assert result.edges[0].type == 'copy'
    assert result.copybook_references[0].resolved is True


def test_missing_program_and_copybook_are_reported():
    result = A.analyze({'A.cob': "PROGRAM-ID. A. COPY GHOST. CALL 'PAYMENT-SVC'."})
    assert result.missing_programs == ['PAYMENT-SVC']
    assert result.missing_copybooks == ['GHOST']
    assert result.warnings
    node = next(n for n in result.nodes if n.id == 'copy:GHOST')
    assert node.missing is True


def test_dynamic_call_resolved_by_move_and_value():
    src = """PROGRAM-ID. MAIN.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01 WS-A PIC X(8) VALUE 'BETA'.
       01 WS-B PIC X(8).
       PROCEDURE DIVISION.
           CALL WS-A.
           MOVE 'GAMMA' TO WS-B.
           CALL WS-B.
           MOVE WS-B TO WS-A.
           CALL WS-A.
    """
    result = A.analyze({'MAIN.cob': src, 'BETA.cob': 'PROGRAM-ID. BETA.',
                        'GAMMA.cob': 'PROGRAM-ID. GAMMA.'})
    dyn = [c for c in result.calls if c.kind == 'dynamic']
    assert [(c.target, c.via, c.resolved) for c in dyn] == [
        ('BETA', 'value', True), ('GAMMA', 'move', True), ('GAMMA', 'move', True)]
    assert result.metrics['dynamic_resolved'] == 3


def test_dynamic_call_uses_value_at_call_point():
    src = ("PROGRAM-ID. M. PROCEDURE DIVISION. "
           "MOVE 'ONE' TO WS-X. CALL WS-X. MOVE 'TWO' TO WS-X. CALL WS-X.")
    result = A.analyze({'M.cob': src, 'ONE.cob': 'PROGRAM-ID. ONE.',
                        'TWO.cob': 'PROGRAM-ID. TWO.'})
    assert [c.target for c in result.calls] == ['ONE', 'TWO']


def test_unknown_move_clears_known_value():
    src = ("PROGRAM-ID. M. PROCEDURE DIVISION. MOVE 'ONE' TO WS-X. "
           "MOVE WS-INPUT TO WS-X. CALL WS-X.")
    result = A.analyze({'M.cob': src, 'ONE.cob': 'PROGRAM-ID. ONE.'})
    call = result.calls[0]
    assert call.target is None and call.identifier == 'WS-X' and call.via is None


def test_comments_and_strings_do_not_create_calls():
    src = """       IDENTIFICATION DIVISION.
       PROGRAM-ID. M.
       PROCEDURE DIVISION.
      *    CALL 'FAKE-ONE'.
           DISPLAY "CALL 'FAKE-TWO'".
           CALL 'REAL'. *> CALL 'FAKE-THREE'
    """
    result = A.analyze({'M.cob': src, 'REAL.cob': 'PROGRAM-ID. REAL.'})
    assert [c.target for c in result.calls] == ['REAL']


def test_nested_programs_and_self_cycle():
    src = ("PROGRAM-ID. OUTER. PROCEDURE DIVISION. CALL 'INNER'. "
           "PROGRAM-ID. INNER. PROCEDURE DIVISION. CALL 'INNER'. "
           "END PROGRAM INNER.")
    result = A.analyze({'ALL.cob': src})
    assert result.programs == ['INNER', 'OUTER']
    assert result.cycles == [['INNER']]
    assert next(n for n in result.nodes if n.id == 'INNER').in_cycle is True


def test_duplicate_programs_warn_and_merge():
    result = A.analyze({'A1.cob': "PROGRAM-ID. A. CALL 'B'.",
                        'A2.cob': "PROGRAM-ID. A. CALL 'C'.",
                        'B.cob': 'PROGRAM-ID. B.', 'C.cob': 'PROGRAM-ID. C.'})
    assert result.duplicate_programs == ['A']
    assert result.metrics['resolved_calls'] == 2
    assert any('mais de uma vez' in w for w in result.warnings)


def test_copy_with_library_and_quoted_name():
    result = A.analyze({'A.cob': "PROGRAM-ID. A. COPY REC IN MYLIB. COPY 'OTHER'.",
                        'REC.cpy': '01 X PIC X.', 'OTHER.cpy': '01 Y PIC X.'})
    refs = {r.copybook: r for r in result.copybook_references}
    assert refs['REC'].library == 'MYLIB'
    assert refs['OTHER'].resolved is True


def test_impact_of_copybook_and_unknown_target():
    result = A.analyze({'A.cob': "PROGRAM-ID. A. COPY REC. CALL 'B'.",
                        'B.cob': 'PROGRAM-ID. B. COPY REC.',
                        'REC.cpy': '01 X PIC X.'})
    assert A.impact(result, 'REC').affected == ['A', 'B']
    try:
        A.impact(result, 'NOPE')
        raise AssertionError('deveria levantar KeyError')
    except KeyError:
        pass


def test_edges_aggregate_counts_and_fan_metrics():
    result = A.analyze({'A.cob': "PROGRAM-ID. A. CALL 'B'. CALL 'B'. CALL 'C'.",
                        'B.cob': 'PROGRAM-ID. B.', 'C.cob': "PROGRAM-ID. C. CALL 'B'."})
    edge = next(e for e in result.edges if e.source == 'A' and e.target == 'B')
    assert edge.count == 2
    node_b = next(n for n in result.nodes if n.id == 'B')
    assert (node_b.fan_in, node_b.fan_out) == (2, 0)
