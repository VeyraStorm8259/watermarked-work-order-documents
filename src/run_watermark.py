from pathlib import Path
import os

from watermark_service import WorkOrder, client_from_environment, share_work_order


def main() -> None:
    order = WorkOrder("WO-1042", "dispatched", "Mina Chen", "call customer tomorrow")
    bucket = os.environ.get("INFRAI_BUCKET")
    if not bucket:
        raise SystemExit("Set INFRAI_BUCKET to an existing storage bucket before running the example")
    result = share_work_order(order, Path("sample.pdf").read_bytes(), client_from_environment(), bucket)
    print(f"Shared {result['work_order_id']}: {result['share_url']}")


if __name__ == "__main__":
    main()
