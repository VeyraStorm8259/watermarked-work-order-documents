from src.watermark_service import WorkOrder, watermark_label


def test_watermark_label_carries_dispatch_and_follow_up_context() -> None:
    order = WorkOrder("WO-7", "awaiting_parts", "Lee", "send inspection notes")

    assert watermark_label(order) == "WO WO-7 | awaiting_parts | Lee | send inspection notes"
