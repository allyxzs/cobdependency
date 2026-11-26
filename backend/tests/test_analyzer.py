from app.analyzer import DependencyAnalyzer

def test_dependencies_cycles_orphans_and_impact():
    sources={'A.cob':'IDENTIFICATION DIVISION. PROGRAM-ID. A. PROCEDURE DIVISION. CALL "B". CALL X.','B.cob':'IDENTIFICATION DIVISION. PROGRAM-ID. B. PROCEDURE DIVISION. CALL "C".','C.cob':'IDENTIFICATION DIVISION. PROGRAM-ID. C. PROCEDURE DIVISION. CALL "A".','ROOT.cob':'IDENTIFICATION DIVISION. PROGRAM-ID. ROOT.'}
    result=DependencyAnalyzer().analyze(sources)
    assert result.metrics['programs']==4
    assert any(set(c)=={'A','B','C'} for c in result.cycles)
    assert 'ROOT' in result.orphans
    assert len(result.unresolved_dynamic_calls)==1
    assert DependencyAnalyzer().impact(result,'C').affected==['A','B']

def test_copybook():
    result=DependencyAnalyzer().analyze({'A.cob':'PROGRAM-ID. A. COPY COMMON.','COMMON.cpy':'01 FIELD PIC X.'})
    assert result.copybooks==['COMMON']
    assert result.edges[0].type=='copy'
