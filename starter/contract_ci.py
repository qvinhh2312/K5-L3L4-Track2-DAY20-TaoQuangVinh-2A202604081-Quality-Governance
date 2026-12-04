from typing import Literal

from lib.contracts import (contract_columns, contract_primary_key, enum, fixture_valid, logical_type,
                           migration_matches, valid_contract, version)
from lib.types import Approval, Change, CiResult, Contract, Migration, Ownership


def classify_changes(base: Contract, proposed: Contract) -> list[Change]:
    """Nhận hợp đồng ODCS base và candidate đã đọc.
    Trả danh sách Change có trường, dạng thay đổi và mức tương thích.
    Đổi tên được biểu diễn bằng hai thay đổi. Xét cả enum, khóa chính và mô tả.
    Đổi status thành order_status từ 1.4.0 lên 1.5.0 tạo 2 thay đổi phá tương thích.
    kind thuộc REMOVE, ADD, TYPE, REQUIRED, ENUM, DESCRIPTION, CLASSIFICATION, PRIMARY_KEY.
    classification là BREAKING hoặc COMPATIBLE theo docs/CONTRACT_RULES.md.
    Phần cột mất và cột thêm đã cấp sẵn. Cần bổ sung cột chung và khóa chính.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    old, new = contract_columns(base), contract_columns(proposed)
    changes = []
    for field in sorted(old.keys() - new.keys()):
        changes.append(Change(field, "REMOVE", "BREAKING", old[field]))
    for field in sorted(new.keys() - old.keys()):
        classification = "BREAKING" if new[field].get("required") else "COMPATIBLE"
        changes.append(Change(field, "ADD", classification, after=new[field]))
    for field in sorted(old.keys() & new.keys()):
        before, after = old[field], new[field]
        old_type, new_type = logical_type(before), logical_type(after)
        if old_type != new_type:
            widened = (old_type, new_type) == ("int", "bigint")
            changes.append(Change(field, "TYPE", "COMPATIBLE" if widened else "BREAKING",
                                  old_type, new_type))
        was_required, is_required = bool(before.get("required")), bool(after.get("required"))
        if was_required != is_required:
            changes.append(Change(field, "REQUIRED", "BREAKING" if is_required else "COMPATIBLE",
                                  was_required, is_required))
        old_domain, new_domain = enum(before), enum(after)
        old_set = None if old_domain is None else set(old_domain)
        new_set = None if new_domain is None else set(new_domain)
        if old_set != new_set:
            # Bỏ enum là mở rộng miền; thêm enum mới hoặc mất giá trị là thu hẹp.
            widened = new_set is None or (old_set is not None and old_set <= new_set)
            changes.append(Change(field, "ENUM", "COMPATIBLE" if widened else "BREAKING",
                                  old_domain, new_domain))
        for key, kind in (("description", "DESCRIPTION"), ("classification", "CLASSIFICATION")):
            if before.get(key) != after.get(key):
                changes.append(Change(field, kind, "COMPATIBLE", before.get(key), after.get(key)))
    old_key, new_key = contract_primary_key(base), contract_primary_key(proposed)
    if old_key != new_key:
        changes.append(Change(",".join(new_key), "PRIMARY_KEY", "BREAKING", list(old_key), list(new_key)))
    return changes


def required_bump(changes: list[Change]) -> Literal["major", "minor", "patch"]:
    """Nhận danh sách Change từ phép so hợp đồng.
    Trả major, minor hoặc patch tối thiểu theo thay đổi nghiêm trọng nhất.
    Danh sách rỗng có mức tối thiểu patch.
    Thêm 1 cột optional và sửa 1 mô tả yêu cầu minor, ví dụ 1.4.0 lên 1.5.0.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if any(change.classification == "BREAKING" for change in changes):
        return "major"
    if any(change.kind != "DESCRIPTION" for change in changes):
        return "minor"
    return "patch"


def contract_gate(base: Contract, proposed: Contract, migration: Migration | None,
                  trusted_approvals: list[Approval], ownership: Ownership,
                  rows: list[dict[str, object]]) -> CiResult:
    """Nhận base, candidate, migration tùy chọn, registry phê duyệt tin cậy, ownership và các hàng fixture.
    Trả CiResult(decision, reason, fixture_check, changes). decision là PASS hoặc BLOCK.
    reason theo bảng "Thứ tự quyết định" trong docs/CONTRACT_RULES.md. Hai reason khi PASS là
    COMPATIBLE_CHANGE (không tăng major) và MIGRATION_VERIFIED (tăng major).
    fixture_check là SKIPPED khi chưa chạy fixture, PASS hoặc FAIL khi đã chạy.
    version(contract) trả bộ số (major, minor, patch). migration_matches và fixture_valid
    được cấp sẵn trong lib/contracts.py.
    Kiểm hình dạng và phiên bản trước khi kiểm phê duyệt, migration và fixture. Fixture rỗng không xác nhận migration.
    Đổi cột ở 1.5.0 bị BLOCK. Candidate 2.0.0 cần đủ phê duyệt khớp digest và fixture đạt.

    Khi bị kẹt, xem docs/PSEUDOCODE.md và Ch4 s32–s44, Ch6 s59–s66 và s95.
    """
    if (not valid_contract(base) or not valid_contract(proposed)
            or base.document["id"] != proposed.document["id"]):
        return CiResult("BLOCK", "INVALID_CONTRACT")
    changes = classify_changes(base, proposed)
    old, new = version(base), version(proposed)
    bump = required_bump(changes)
    major = new[0] > old[0]

    def block(reason, fixture_check="SKIPPED"):
        return CiResult("BLOCK", reason, fixture_check, changes)

    if bump == "major" and not major:
        return block("BREAKING_REQUIRES_MAJOR")
    if (bump == "minor" and new[:2] <= old[:2]) or new <= old:
        return block("VERSION_BUMP_TOO_SMALL")
    if major:
        # Phê duyệt chỉ tính khi khớp cả phiên bản lẫn digest của đúng tệp candidate.
        approved = {item.consumer_id for item in trusted_approvals
                    if item.to_version == proposed.document["version"]
                    and item.candidate_sha256 == proposed.sha256}
        if ownership.required_consumers - approved:
            return block("MISSING_CONSUMER_APPROVAL")
        if not migration_matches(base, proposed, migration):
            return block("MIGRATION_MISMATCH")
    if not fixture_valid(proposed, rows, migration if major else None):
        return block("FIXTURE_FAILED", "FAIL")
    return CiResult("PASS", "MIGRATION_VERIFIED" if major else "COMPATIBLE_CHANGE", "PASS", changes)
