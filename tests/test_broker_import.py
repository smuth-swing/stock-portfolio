# -*- coding: utf-8 -*-
"""
<<<<<<< HEAD
증권사(키움증권/LS증권) 거래내역 가져오기 UI 및 연동 E2E 검증 테스트
실행 방법: python tests/test_broker_import.py
사전 조건: 로컬 서버(http://127.0.0.1:5000) 실행 중
=======
증권사(키움증권/LS증권) 거래내역 가져오기 UI 및 다중 계좌 연동 E2E 검증 테스트
실행 방법: python tests/test_broker_import.py
사전 조건: 로컬 서버(http://localhost:5000) 실행 중
>>>>>>> main
"""

import json
import sys
import urllib.request
from playwright.sync_api import sync_playwright

BASE_URL = "http://localhost:5000"


def check_server_alive():
    try:
        with urllib.request.urlopen(f"{BASE_URL}/api/kiwoom/config", timeout=3) as resp:
            assert resp.status == 200, f"예상치 못한 상태 코드: {resp.status}"
    except Exception as exc:
        raise RuntimeError(f"로컬 서버({BASE_URL})가 실행 중인지 확인해주세요: {exc}") from exc


def run_tests():
    check_server_alive()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page_errors = []
        console_errors = []
        page.on("pageerror", lambda err: page_errors.append(str(err)))
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )

<<<<<<< HEAD
        # 1. 페이지 접속 및 스크립트 로드 확인
        print("[1/7] 페이지 로드 및 전역 함수 확인...")
=======
        # 1. 페이지 접속 및 전역 함수 확인
        print("[1/9] 페이지 로드 및 전역 함수 확인...")
>>>>>>> main
        page.goto(BASE_URL, wait_until="networkidle")
        funcs_ok = page.evaluate(
            """() => ({
                renderLsTradesResult: typeof renderLsTradesResult === 'function',
                calculateTradeInvestment: typeof calculateTradeInvestment === 'function',
                collectSelectedImportTrades: typeof collectSelectedImportTrades === 'function',
<<<<<<< HEAD
=======
                toggleAllKiwoomAccounts: typeof toggleAllKiwoomAccounts === 'function',
                getSelectedKiwoomAccounts: typeof getSelectedKiwoomAccounts === 'function',
>>>>>>> main
                fetchKiwoomTrades: typeof fetchKiwoomTrades === 'function',
                importKiwoomTrades: typeof importKiwoomTrades === 'function',
            })"""
        )
        assert all(funcs_ok.values()), f"필수 함수 누락: {funcs_ok}"

<<<<<<< HEAD
        # 매매일지 탭 열기 (패널 표시용)
=======
        # 매매일지 패널 표시
>>>>>>> main
        page.evaluate(
            """() => {
                const jp = document.getElementById('journal-panel');
                if (jp) jp.classList.remove('hidden');
            }"""
        )

<<<<<<< HEAD
        # 2. 패널 펼치기 및 키움 탭 전환
        print("[2/7] 증권사 가져오기 패널 열기 및 키움 탭 전환...")
=======
        # 2. 키움 탭 전환 및 체크박스 리스트 UI 확인 (드롭다운 제거 확인)
        print("[2/9] 키움 계좌 체크박스 리스트 UI 및 전체선택/부분선택 동작 확인...")
>>>>>>> main
        page.evaluate("toggleBrokerImportPanel()")
        page.click("#tab-btn-kiwoom")
        page.wait_for_timeout(400)

<<<<<<< HEAD
        kiwoom_dates = page.evaluate(
            """() => ({
                from: document.getElementById('kiwoom-from-date')?.value,
                to: document.getElementById('kiwoom-to-date')?.value,
                broker: currentBroker,
            })"""
        )
        assert kiwoom_dates["broker"] == "kiwoom", kiwoom_dates
        assert kiwoom_dates["from"] and kiwoom_dates["to"], kiwoom_dates

        # 3. 실제 서버 /api/kiwoom/fetch-trades 호출 시 ReferenceError 미발생 검증
        print("[3/7] 실제 서버 키움 조회 호출 시 ReferenceError 미발생 검증...")
=======
        assert page.locator("#kiwoom-account-select").count() == 0, "기존 드롭다운이 남아 있음"
        cb_count = page.locator(".kiwoom-account-cb").count()
        assert cb_count == 4, f"기대한 키움 계좌 체크박스 4개 아님: {cb_count}"

        # 전체 선택 클릭 -> 4개 모두 체크 및 selected 클래스 적용
        page.click("#kiwoom-select-all")
        selected_all = page.evaluate("getSelectedKiwoomAccounts()")
        assert len(selected_all) == 4, f"전체 선택 실패: {selected_all}"
        assert page.locator(".kiwoom-account-chip.selected").count() == 4

        # 1개 해제 -> indeterminate 상태 확인
        page.locator(".kiwoom-account-cb").nth(1).uncheck()
        indeterminate_state = page.evaluate(
            """() => {
                const sa = document.getElementById('kiwoom-select-all');
                return { checked: sa.checked, indeterminate: sa.indeterminate };
            }"""
        )
        assert not indeterminate_state["checked"] and indeterminate_state["indeterminate"], indeterminate_state

        # 모두 해제 후 조회 시 경고창 확인
        page.click("#kiwoom-select-all")  # indeterminate -> checked
        page.click("#kiwoom-select-all")  # checked -> unchecked
        assert len(page.evaluate("getSelectedKiwoomAccounts()")) == 0
        alert_msgs = []
        page.once("dialog", lambda d: (alert_msgs.append(d.message), d.accept()))
        page.click("#kiwoom-fetch-btn")
        assert alert_msgs and "1개 이상 선택" in alert_msgs[0], f"계좌 미선택 경고 미발생: {alert_msgs}"

        # 다시 첫 번째 계좌만 선택
        page.locator(".kiwoom-account-cb").nth(0).check()
        assert len(page.evaluate("getSelectedKiwoomAccounts()")) == 1

        # 3. 실제 서버 /api/kiwoom/fetch-trades 호출 시 ReferenceError 미발생 검증
        print("[3/9] 실제 서버 키움 조회 호출 시 ReferenceError 미발생 검증...")
>>>>>>> main
        page.click("#kiwoom-fetch-btn")
        page.wait_for_function(
            "() => !document.getElementById('kiwoom-fetch-btn').disabled",
            timeout=20000,
        )
        status_text_real = page.locator("#ls-status-msg").inner_text() if page.locator("#ls-status-msg").is_visible() else ""
        result_visible_real = page.locator("#ls-trades-result").is_visible()
        print(f"    실제 서버 응답 상태: status_visible={bool(status_text_real)}, result_visible={result_visible_real}, msg={status_text_real!r}")
<<<<<<< HEAD
        assert "renderLsTradesResult is not defined" not in status_text_real, (
            f"renderLsTradesResult 오류 재발: {status_text_real}"
        )
        assert "Failed to fetch" not in status_text_real, f"실제 서버 호출 실패: {status_text_real}"

        # 4. 키움 0건 응답 처리 검증
        print("[4/7] 키움 거래내역 0건 응답 UI 처리 검증...")
=======
        assert "renderLsTradesResult is not defined" not in status_text_real, status_text_real
        assert "Failed to fetch" not in status_text_real, status_text_real

        # 4. 키움 0건 응답 처리 검증
        print("[4/9] 키움 거래내역 0건 응답 UI 처리 검증...")
>>>>>>> main
        def handle_kiwoom_empty(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"success": True, "count": 0, "trades": []}),
            )

        page.route("**/api/kiwoom/fetch-trades", handle_kiwoom_empty)
        page.click("#kiwoom-fetch-btn")
        page.wait_for_function("() => !document.getElementById('kiwoom-fetch-btn').disabled")
        assert page.locator("#ls-status-msg").is_visible()
        assert "거래 내역이 없습니다" in page.locator("#ls-status-msg").inner_text()
        assert not page.locator("#ls-trades-result").is_visible()
        page.unroute("**/api/kiwoom/fetch-trades", handle_kiwoom_empty)

<<<<<<< HEAD
        # 5. 키움 복수 거래내역 렌더링 + 동적 투자금 재계산 + 합치기 검증
        print("[5/7] 키움 복수 거래내역 렌더링·재계산·합치기 검증...")
        sample_trades = [
            {
                "date": "2026-12-13",
                "ticker": "005930",
                "name": "삼성전자",
                "type": "매수",
                "qty": 10,
                "price": 70000,
                "amount": 700000,
                "investment": 100,
                "fee": 1000,
                "ordno": "1001",
                "_source": "kiwoom_api",
                "account": "11592223",
            },
            {
                "date": "2026-12-13",
                "ticker": "005930",
                "name": "삼성전자",
                "type": "매수",
                "qty": 20,
                "price": 75000,
                "amount": 1500000,
                "investment": 200,
                "fee": 1500,
                "ordno": "1002",
                "_source": "kiwoom_api",
                "account": "11592223",
            },
            {
                "date": "2026-12-13",
                "ticker": "000660",
                "name": "SK하이닉스",
                "type": "매도",
                "qty": 5,
                "price": 200000,
                "amount": 1000000,
                "investment": 0,
                "fee": 2000,
                "ordno": "1003",
                "_source": "kiwoom_api",
                "account": "11592223",
            },
        ]

        def handle_kiwoom_list(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"success": True, "count": len(sample_trades), "trades": sample_trades}),
            )

        page.route("**/api/kiwoom/fetch-trades", handle_kiwoom_list)
        page.click("#kiwoom-fetch-btn")
        page.wait_for_selector("#ls-trades-result", state="visible")

        assert "조회 결과: 3건" in page.locator("#ls-result-count").inner_text()
        assert page.locator(".ls-trade-cb").count() == 3

        # 합치기 실행 후 2건으로 축소 및 합치기 이후 동적 재계산 유지 확인
        page.click("button[onclick='groupLsTrades()']")
        assert "조회 결과: 2건 (합치기 완료)" in page.locator("#ls-result-count").inner_text()
        assert page.locator(".ls-trade-cb").count() == 2

        # 정렬 후 SK하이닉스(매도) 또는 삼성전자(매수) 수량 변경 시 투자금 재계산 확인
        buy_idx = page.evaluate(
            """() => {
                const inputs = Array.from(document.querySelectorAll('.ls-trade-name'));
                const target = inputs.find(el => el.value === '삼성전자');
                return target ? target.dataset.idx : null;
            }"""
        )
        assert buy_idx is not None
        qty_locator = page.locator(f".ls-trade-qty[data-idx='{buy_idx}']")
        inv_locator = page.locator(f".ls-trade-inv[data-idx='{buy_idx}']")
        assert qty_locator.input_value() == "30"

=======
        # 5. 다중 계좌(2개) 체크 후 한 번에 조회 및 계좌 배지/정렬 검증
        print("[5/9] 다중 계좌(2개) 체크 조회·병합·계좌 배지 검증...")
        page.locator(".kiwoom-account-cb").nth(1).check()
        selected_two = page.evaluate("getSelectedKiwoomAccounts()")
        assert len(selected_two) == 2, selected_two

        requested_accounts = []
        sample_by_account = {
            selected_two[0]: [
                {
                    "date": "2026-12-13",
                    "ticker": "005930",
                    "name": "삼성전자",
                    "type": "매수",
                    "qty": 10,
                    "price": 70000,
                    "amount": 700000,
                    "investment": 100,
                    "fee": 1000,
                    "ordno": "1001",
                    "_source": "kiwoom_api",
                    "account": selected_two[0],
                },
                {
                    "date": "2026-12-13",
                    "ticker": "005930",
                    "name": "삼성전자",
                    "type": "매수",
                    "qty": 20,
                    "price": 75000,
                    "amount": 1500000,
                    "investment": 200,
                    "fee": 1500,
                    "ordno": "1002",
                    "_source": "kiwoom_api",
                    "account": selected_two[0],
                },
            ],
            selected_two[1]: [
                {
                    "date": "2026-12-12",
                    "ticker": "000660",
                    "name": "SK하이닉스",
                    "type": "매도",
                    "qty": 5,
                    "price": 200000,
                    "amount": 1000000,
                    "investment": 0,
                    "fee": 2000,
                    "ordno": "2001",
                    "_source": "kiwoom_api",
                    "account": selected_two[1],
                },
            ],
        }

        def handle_kiwoom_multi(route):
            body = route.request.post_data_json or {}
            acnt = body.get("account", "")
            requested_accounts.append(acnt)
            trades = sample_by_account.get(acnt, [])
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"success": True, "count": len(trades), "trades": trades}),
            )

        page.route("**/api/kiwoom/fetch-trades", handle_kiwoom_multi)
        page.click("#kiwoom-fetch-btn")
        page.wait_for_selector("#ls-trades-result", state="visible")

        assert requested_accounts == selected_two, f"요청 계좌 불일치: {requested_accounts} != {selected_two}"
        assert "조회 결과: 3건" in page.locator("#ls-result-count").inner_text()
        assert page.locator(".kiwoom-trade-account-badge").count() == 3
        # 날짜순 정렬 확인 (2026-12-12 먼저)
        first_date = page.locator(".ls-trade-date[data-idx='0']").input_value()
        assert first_date == "2026-12-12", f"날짜 정렬 오류: {first_date}"

        # 6. 일부 계좌 실패 + 일부 성공 시 부분 경고 및 정상 결과 공존 확인
        print("[6/9] 다중 계좌 중 일부 계좌 실패 시 부분 경고 + 성공 건 렌더링 검증...")
        def handle_kiwoom_partial(route):
            body = route.request.post_data_json or {}
            acnt = body.get("account", "")
            if acnt == selected_two[1]:
                route.fulfill(
                    status=400,
                    content_type="application/json",
                    body=json.dumps({"error": "Secret Key 미설정"}),
                )
            else:
                trades = sample_by_account.get(acnt, [])
                route.fulfill(
                    status=200,
                    content_type="application/json",
                    body=json.dumps({"success": True, "count": len(trades), "trades": trades}),
                )

        page.unroute("**/api/kiwoom/fetch-trades", handle_kiwoom_multi)
        page.route("**/api/kiwoom/fetch-trades", handle_kiwoom_partial)
        page.click("#kiwoom-fetch-btn")
        page.wait_for_selector("#ls-trades-result", state="visible")
        assert "조회 결과: 2건" in page.locator("#ls-result-count").inner_text()
        assert page.locator("#ls-status-msg").is_visible()
        assert "일부 계좌 조회 실패" in page.locator("#ls-status-msg").inner_text()
        page.unroute("**/api/kiwoom/fetch-trades", handle_kiwoom_partial)

        # 7. 같은 거래 합치기 및 합치기 이후 동적 재계산 유지 확인
        print("[7/9] 같은 거래 합치기 및 합치기 후 동적 투자금 재계산 검증...")
        page.click("button[onclick='groupLsTrades()']")
        assert "조회 결과: 1건 (합치기 완료)" in page.locator("#ls-result-count").inner_text()
        qty_locator = page.locator(".ls-trade-qty[data-idx='0']")
        inv_locator = page.locator(".ls-trade-inv[data-idx='0']")
        assert qty_locator.input_value() == "30"
>>>>>>> main
        before_inv = inv_locator.input_value()
        qty_locator.fill("100")
        qty_locator.dispatch_event("input")
        after_inv = inv_locator.input_value()
<<<<<<< HEAD
        assert before_inv != after_inv, f"합치기 후 동적 투자금 재계산 미동작: {before_inv} -> {after_inv}"

        # 6. 키움 선택 저장 시 .ls-trade-inv 수정값 및 file fallback 전송 검증
        print("[6/7] 키움 선택 저장 페이로드 검증...")
=======
        assert before_inv != after_inv, f"합치기 후 재계산 미동작: {before_inv} -> {after_inv}"

        # 8. 키움 선택 저장 페이로드 검증
        print("[8/9] 키움 선택 저장 페이로드 검증...")
>>>>>>> main
        inv_locator.fill("1234")
        captured_kiwoom_save = {}

        def handle_kiwoom_save(route):
            captured_kiwoom_save["payload"] = route.request.post_data_json
            route.fulfill(
                status=200,
                content_type="application/json",
<<<<<<< HEAD
                body=json.dumps({"success": True, "saved": 2, "message": "2건 저장 완료"}),
=======
                body=json.dumps({"success": True, "saved": 1, "message": "1건 저장 완료"}),
>>>>>>> main
            )

        page.route("**/api/kiwoom/import-trades", handle_kiwoom_save)
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("button[onclick='importActiveBrokerTrades()']")
        page.wait_for_function("() => !document.getElementById('ls-trades-result').offsetParent", timeout=5000)

        saved_payload = captured_kiwoom_save.get("payload", {})
        assert saved_payload.get("file"), f"file 누락: {saved_payload}"
<<<<<<< HEAD
        saved_samsung = next((t for t in saved_payload.get("trades", []) if t.get("name") == "삼성전자"), None)
        assert saved_samsung is not None and saved_samsung.get("investment") == 1234, (
            f"투자금 수정값 반영 실패: {saved_samsung}"
        )
        page.unroute("**/api/kiwoom/fetch-trades", handle_kiwoom_list)
        page.unroute("**/api/kiwoom/import-trades", handle_kiwoom_save)

        # 7. LS증권 탭 회귀 테스트
        print("[7/7] LS증권 탭 조회·렌더링 회귀 검증...")
=======
        assert saved_payload["trades"][0]["investment"] == 1234, saved_payload
        page.unroute("**/api/kiwoom/import-trades", handle_kiwoom_save)

        # 9. LS증권 탭 회귀 검증
        print("[9/9] LS증권 탭 조회·렌더링 회귀 검증...")
>>>>>>> main
        page.evaluate("toggleBrokerImportPanel()")
        page.click("#tab-btn-ls")
        page.wait_for_timeout(300)

        def handle_ls_list(route):
            route.fulfill(
                status=200,
                content_type="application/json",
<<<<<<< HEAD
                body=json.dumps({"success": True, "count": 1, "trades": [sample_trades[0]]}),
=======
                body=json.dumps({"success": True, "count": 1, "trades": [sample_by_account[selected_two[0]][0]]}),
>>>>>>> main
            )

        page.route("**/api/ls/fetch-trades", handle_ls_list)
        page.click("#ls-fetch-btn")
        page.wait_for_selector("#ls-trades-result", state="visible")
        assert "조회 결과: 1건" in page.locator("#ls-result-count").inner_text()
        page.unroute("**/api/ls/fetch-trades", handle_ls_list)

        assert not page_errors, f"페이지 JS 오류 발생: {page_errors}"
        assert not console_errors, f"콘솔 에러 발생: {console_errors}"

        browser.close()
<<<<<<< HEAD
        print("✅ 모든 증권사 거래내역 가져오기 E2E 검증 통과!")
=======
        print("✅ 모든 증권사 다중 계좌 체크박스 및 거래내역 가져오기 E2E 검증 통과!")
>>>>>>> main


if __name__ == "__main__":
    try:
        run_tests()
    except AssertionError as e:
        print(f"❌ 테스트 실패: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 테스트 실행 오류: {e}")
        sys.exit(1)
