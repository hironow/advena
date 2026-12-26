from dataclasses import dataclass
from typing import Any

from src.domain.broadcast_day import MstBook


@dataclass(frozen=True)
class BookPrompt:
    text: str
    unsupported_values: tuple[Any, ...]


def convert_to_book_prompt(
    mst_book: MstBook, number: int, ng_words: list[str]
) -> BookPrompt:
    """MstBookをLLMに渡すだけの情報にする"""
    # linkはいらない
    # metadataのnullばっかりの項目はいらない
    # publishedはJSTに変換する
    # thumbnail_linkもいらない

    title = mst_book.title
    summary = mst_book.summary

    # metadataは全ての項目が null の場合はkeyを表示しない
    # 1つでもnullでない場合は表示する(nullは None と表記)
    metadata_str = ""
    unsupported_values: list[Any] = []
    keys = mst_book.metadata.keys()
    sorted_keys = sorted(keys)
    for key in sorted_keys:
        # skipして良いkey
        if key in [
            "bibRecordCategory",
            "publicationPlace",
            "title",
            "identifier",
            "price",
            "language",
            "extent",
        ]:
            continue

        mdata = mst_book.metadata[key]
        if mdata is None:
            continue
        # skipパターン
        match mdata:
            case str() if mdata == "":
                continue
            case list() if len(mdata) == 0 or all(x is None for x in mdata):
                continue
            case dict() if len(mdata) == 0 or all(x is None for x in mdata.values()):
                continue
        # displayパターン
        match mdata:
            case str():
                metadata_str += f"* {key}: {mdata}\n"
            case list():
                # tagのようなものにsensitiveが入りやすい。全体に影響を与えるので割愛
                if key in ["value"]:
                    if any(str(d) in ng_words for d in mdata):
                        continue

                metadata_str += f"* {key}: {', '.join([str(d) for d in mdata])}\n"

            case dict():
                metadata_str += (
                    f"* {key}: {','.join([f'{k}:{v}' for k, v in mdata.items()])}\n"
                )
            case _:
                unsupported_values.append(mdata)

    return BookPrompt(
        text=f"{number}冊目 title:{title}\nsummary:{summary}\nmetadata:\n{metadata_str}",
        unsupported_values=tuple(unsupported_values),
    )
