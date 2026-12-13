# -*- coding: utf-8 -*-
"""
증권사(키움증권/LS증권) 거래내역 가져오기 UI 및 연동 E2E 검증 테스트
실행 방법: python tests/test_broker_import.py
사전 조건: 로컬 서버(http://127.0.0.1:5000) 실행 중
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

        # 1. 페이지 접속 및 스크립트 로드 확인
        print("[1/7] 페이지 로드 및 전역 함수 확인...")
        page.goto(BASE_URL, wait_until="networkidle")
        funcs_ok = page.evaluate(
            """() => ({
                renderLsTradesResult: typeof renderLsTradesResult === 'function',
                calculateTradeInvestment: typeof calculateTradeInvestment === 'function',
                collectSelectedImportTrades: typeof collectSelectedImportTrades === 'function',
                fetchKiwoomTrades: typeof fetchKiwoomTrades === 'function',
                importKiwoomTrades: typeof importKiwoomTrades === 'function',
            })"""
        )
        assert all(funcs_ok.values()), f"필수 함수 누락: {funcs_ok}"

        # 매매일지 탭 열기 (패널 표시용)
        page.evaluate(
            """() => {
                const jp = document.getElementById('journal-panel');
                if (jp) jp.classList.remove('hidden');
            }"""
        )

        # 2. 패널 펼치기 및 키움 탭 전환
        print("[2/7] 증권사 가져오기 패널 열기 및 키움 탭 전환...")
        page.evaluate("toggleBrokerImportPanel()")
        page.click("#tab-btn-kiwoom")
        page.wait_for_timeout(400)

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
        page.click("#kiwoom-fetch-btn")
        page.wait_for_function(
            "() => !document.getElementById('kiwoom-fetch-btn').disabled",
            timeout=20000,
        )
        status_text_real = page.locator("#ls-status-msg").inner_text() if page.locator("#ls-status-msg").is_visible() else ""
        result_visible_real = page.locator("#ls-trades-result").is_visible()
        print(f"    실제 서버 응답 상태: status_visible={bool(status_text_real)}, result_visible={result_visible_real}, msg={status_text_real!r}")
        assert "renderLsTradesResult is not defined" not in status_text_real, (
            f"renderLsTradesResult 오류 재발: {status_text_real}"
        )
        assert "Failed to fetch" not in status_text_real, f"실제 서버 호출 실패: {status_text_real}"

        # 4. 키움 0건 응답 처리 검증
        print("[4/7] 키움 거래내역 0건 응답 UI 처리 검증...")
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

        before_inv = inv_locator.input_value()
        qty_locator.fill("100")
        qty_locator.dispatch_event("input")
        after_inv = inv_locator.input_value()
        assert before_inv != after_inv, f"합치기 후 동적 투자금 재계산 미동작: {before_inv} -> {after_inv}"

        # 6. 키움 선택 저장 시 .ls-trade-inv 수정값 및 file fallback 전송 검증
        print("[6/7] 키움 선택 저장 페이로드 검증...")
        inv_locator.fill("1234")
        captured_kiwoom_save = {}

        def handle_kiwoom_save(route):
            captured_kiwoom_save["payload"] = route.request.post_data_json
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"success": True, "saved": 2, "message": "2건 저장 완료"}),
            )

        page.route("**/api/kiwoom/import-trades", handle_kiwoom_save)
        page.once("dialog", lambda dialog: dialog.accept())
        page.click("button[onclick='importActiveBrokerTrades()']")
        page.wait_for_function("() => !document.getElementById('ls-trades-result').offsetParent", timeout=5000)

        saved_payload = captured_kiwoom_save.get("payload", {})
        assert saved_payload.get("file"), f"file 누락: {saved_payload}"
        saved_samsung = next((t for t in saved_payload.get("trades", []) if t.get("name") == "삼성전자"), None)
        assert saved_samsung is not None and saved_samsung.get("investment") == 1234, (
            f"투자금 수정값 반영 실패: {saved_samsung}"
        )
        page.unroute("**/api/kiwoom/fetch-trades", handle_kiwoom_list)
        page.unroute("**/api/kiwoom/import-trades", handle_kiwoom_save)

        # 7. LS증권 탭 회귀 테스트
        print("[7/7] LS증권 탭 조회·렌더링 회귀 검증...")
        page.evaluate("toggleBrokerImportPanel()")
        page.click("#tab-btn-ls")
        page.wait_for_timeout(300)

        def handle_ls_list(route):
            route.fulfill(
                status=200,
                content_type="application/json",
                body=json.dumps({"success": True, "count": 1, "trades": [sample_trades[0]]}),
            )

        page.route("**/api/ls/fetch-trades", handle_ls_list)
        page.click("#ls-fetch-btn")
        page.wait_for_selector("#ls-trades-result", state="visible")
        assert "조회 결과: 1건" in page.locator("#ls-result-count").inner_text()
        page.unroute("**/api/ls/fetch-trades", handle_ls_list)

        assert not page_errors, f"페이지 JS 오류 발생: {page_errors}"
        assert not console_errors, f"콘솔 에러 발생: {console_errors}"

        browser.close()
        print("✅ 모든 증권사 거래내역 가져오기 E2E 검증 통과!")


if __name__ == "__main__":
    try:
        run_tests()
    except AssertionError as e:
        print(f"❌ 테스트 실패: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 테스트 실행 오류: {e}")
        sys.exit(1)
