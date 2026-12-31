"""A2 回答/引用指标与治理的构造示例（规则占位，不是 LLM-as-judge，不进 test 结果表）。

命令 `python main.py cases` 会打印四组构造示例：
1. 有引用回答（引用可翻回真实块、通过支持校验）；
2. 不可答拒答（无依据时 refused=True）；
3. 版本冲突（同一规则命中多个 version 时 conflict=True）；
4. 回答/引用指标：Faithfulness、Answer Relevance、Context Precision/Recall 的规则占位。

所有样例都是 **构造示例**：输入用真实 KB 片段或人工拼的 Hit，标注“构造示例/规则占位”，
读数只演示口径，不代表模型能力，也不写入 `results/test_eval.json`。
"""

from __future__ import annotations

from dataclasses import dataclass, field

from answer import answer_from_context, verify_citations
from metrics import (
    answer_relevance_stub,
    context_precision,
    context_recall,
    faithfulness_stub,
)
from retrieve import Hit


@dataclass
class CaseReport:
    case_id: str
    title: str
    query: str
    answer: str
    citations: list[str]
    refused: bool
    conflict: bool
    metrics: dict[str, float] = field(default_factory=dict)
    note: str = ""


def _rule_hit() -> Hit:
    return Hit(
        chunk_id="KB0018#c01",
        doc_id="KB0018",
        score=1.0,
        text="规则：质量问题 15 天内可退换，需检测。\n来源：退换货规则。",
    )


def _faq_hit() -> Hit:
    return Hit(
        chunk_id="KB0049#c01",
        doc_id="KB0049",
        score=1.0,
        text="问：商品有质量问题，15 天内能退换吗？\n答：质量问题 15 天内可退换，需检测。",
    )


def run_cases() -> list[CaseReport]:
    """四组构造示例：有引用回答、拒答、冲突、回答/引用指标（规则占位）。"""
    reports: list[CaseReport] = []

    # 1) 有引用回答：答句被所引片段支持，引用来自上下文。
    hits = [_rule_hit(), _faq_hit()]
    query = "质量问题 15 天内能退换吗？"
    answer = answer_from_context(hits, query)
    context_text = "\n".join(hit.text for hit in hits)
    ok_citations, bad_citations = verify_citations(answer.text, hits)
    reports.append(
        CaseReport(
            case_id="CASE-1",
            title="有引用回答（构造示例）",
            query=query,
            answer=answer.text,
            citations=answer.citations,
            refused=answer.refused,
            conflict=answer.conflict,
            metrics={
                "faithfulness_stub": round(faithfulness_stub(answer.text, context_text), 4),
                "answer_relevance_stub": round(answer_relevance_stub(answer.text, query), 4),
                "context_precision": round(context_precision(hits, ["KB0018", "KB0049"]), 4),
                "context_recall": round(context_recall(hits, ["KB0018", "KB0049"]), 4),
                "citations_valid": 1.0 if ok_citations else 0.0,
            },
            note=f"citations_valid={ok_citations} invalid={bad_citations}（规则占位，非 LLM-as-judge）",
        )
    )

    # 2) 不可答拒答：上下文为空（或没有字面重合）时明确拒答，不拿最相近片段充数。
    empty_hits: list[Hit] = []
    query2 = "运费怎么算？"
    answer2 = answer_from_context(empty_hits, query2)
    reports.append(
        CaseReport(
            case_id="CASE-2",
            title="不可答拒答（构造示例）",
            query=query2,
            answer=answer2.text,
            citations=answer2.citations,
            refused=answer2.refused,
            conflict=answer2.conflict,
            note="上下文为空 → refused=True；不编造、不拿最相近片段充数",
        )
    )

    # 3) 版本冲突：同一规则命中两个不同 version 的片段 → conflict=True 并标注。
    conflict_hits = [
        Hit(
            chunk_id="KB0017#c01",
            doc_id="KB0017",
            score=1.0,
            text="规则：7 天无理由退货。\n来源：退换货规则。",
        ),
        _rule_hit(),
    ]
    versions = {"KB0017": "v1", "KB0018": "v2"}
    answer3 = answer_from_context(conflict_hits, "质量问题 15 天内能退换吗？", versions=versions)
    reports.append(
        CaseReport(
            case_id="CASE-3",
            title="版本冲突（构造示例）",
            query="质量问题 15 天内能退换吗？",
            answer=answer3.text,
            citations=answer3.citations,
            refused=answer3.refused,
            conflict=answer3.conflict,
            note="命中片段 version 不一致（v1/v2）→ conflict=True，回答后标注请人工核对",
        )
    )

    # 4) 回答/引用指标：规则占位，标“构造示例/规则占位”，不进 test 结果表。
    hits4 = [_rule_hit(), _faq_hit()]
    query4 = "质量问题 15 天内能退换吗？"
    answer4 = answer_from_context(hits4, query4)
    context4 = "\n".join(hit.text for hit in hits4)
    reports.append(
        CaseReport(
            case_id="CASE-4",
            title="回答/引用指标（规则占位，构造示例）",
            query=query4,
            answer=answer4.text,
            citations=answer4.citations,
            refused=answer4.refused,
            conflict=answer4.conflict,
            metrics={
                "faithfulness_stub": round(faithfulness_stub(answer4.text, context4), 4),
                "answer_relevance_stub": round(answer_relevance_stub(answer4.text, query4), 4),
                "context_precision": round(context_precision(hits4, ["KB0018", "KB0049"]), 4),
                "context_recall": round(context_recall(hits4, ["KB0018", "KB0049"]), 4),
            },
            note="文档级近似、非 claim 级；字面规则占位不是 LLM-as-judge；不进 test 结果表、不合成总分",
        )
    )

    return reports
