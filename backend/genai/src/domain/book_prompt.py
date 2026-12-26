from dataclasses import dataclass
from typing import Any

from src.domain.broadcast_day import MstBook


@dataclass(frozen=True)
class BookPrompt:
    text: str
    unsupported_values: tuple[Any, ...]


def _is_filled(value: Any) -> bool:
    return value is not None and str(value).strip() != ""


def convert_to_book_prompt(
    mst_book: MstBook, number: int, ng_words: list[str]
) -> BookPrompt:
    """MstBookをLLMに渡すだけの情報にする"""
    # linkはいらない
    # NDL の書誌は、入れ子の要素を改行と空白だけの値で返す

    title = mst_book.title
    summary = mst_book.summary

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
        match mdata:
            case None:
                continue
            case str():
                shown = mdata if _is_filled(mdata) else ""
            case list():
                # tagのようなものにsensitiveが入りやすい。全体に影響を与えるので割愛
                if key in ["value"]:
                    if any(str(d) in ng_words for d in mdata):
                        continue

                shown = ", ".join([str(d) for d in mdata if _is_filled(d)])
            case dict():
                shown = ",".join(
                    [f"{k}:{v}" for k, v in mdata.items() if _is_filled(v)]
                )
            case _:
                unsupported_values.append(mdata)
                continue
        if shown != "":
            metadata_str += f"* {key}: {shown}\n"

    return BookPrompt(
        text=f"{number}冊目 title:{title}\nsummary:{summary}\nmetadata:\n{metadata_str}",
        unsupported_values=tuple(unsupported_values),
    )
