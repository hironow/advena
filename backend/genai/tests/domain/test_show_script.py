from src.domain.show_script import extract_script_block


def test_extract_script_block_found():
    text = """
<html>
<head>
<script>
console.log('Hello World');
</script>
</head>
<body>
<p>Some text</p>
</body>
</html>
"""
    expected = "\nconsole.log('Hello World');\n"
    result = extract_script_block(text)
    assert result is not None
    # 前後の余分な空白を除いて比較
    assert result.strip() == expected.strip()


def test_extract_script_block_not_found():
    text = "<html><body><p>No script here</p></body></html>"
    result = extract_script_block(text)
    assert result is None


def test_extract_script_block_multiple():
    text = """
<script>
console.log('First');
</script>
<script>
console.log('Second');
</script>
"""
    # 最初の <script> ブロックの中身が抽出されるはず
    expected = "\nconsole.log('First');\n"
    result = extract_script_block(text)
    assert result is not None
    assert result.strip() == expected.strip()
