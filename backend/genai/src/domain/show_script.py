import re

SCRIPT_PATTERN = re.compile(r"<script\b[^>]*>(.*?)</script>", re.DOTALL)


def lacks_answer_tags(response: str) -> bool:
    return "<think>" not in response and "<script>" not in response


def extract_script_block(text: str) -> str | None:
    """
    指定の文字列から最初に見つかった <script> タグブロック内の内容を抽出して返します。

    タグ自身 (<script> および </script>) は返り値に含みません。
    もし <script> ブロックが見つからなかった場合は None を返します。

    Args:
        text (str): 対象の文字列

    Returns:
        Optional[str]: 抽出した <script> ブロック内の内容、もしくは None
    """
    match = SCRIPT_PATTERN.search(text)
    if match:
        return match.group(1)
    return None
