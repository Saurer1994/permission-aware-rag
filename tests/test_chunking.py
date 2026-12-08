from app.main import split_text

def test_chunk_overlap():
    text = 'a' * 2000
    chunks = split_text(text, size=500, overlap=100)
    assert len(chunks) >= 4
    assert all(0 < len(c) <= 500 for c in chunks)

def test_empty():
    assert split_text('  \n  ') == []
