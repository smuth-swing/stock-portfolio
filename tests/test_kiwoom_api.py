# -*- coding: utf-8 -*-
"""
kiwoom_api.py 단위 테스트 (kt00007 요청 파라미터 및 응답 파싱 검증)
"""

import unittest
from unittest.mock import MagicMock, patch

import kiwoom_api


class TestKiwoomApi(unittest.TestCase):
    @patch("kiwoom_api.time.sleep")
    @patch("kiwoom_api.requests.post")
    @patch("kiwoom_api.get_access_token", return_value="dummy_token")
    @patch(
        "kiwoom_api.get_account_config",
        return_value={
            "account": "63523834",
            "name": "키움6352",
            "app_key": "app",
            "secret_key": "sec",
            "account_pw": "",
        },
    )
    def test_kt00007_parses_real_response_format(
        self, _mock_cfg, _mock_tok, mock_post, _mock_sleep
    ):
        """실제 kt00007 응답(acnt_ord_cntr_prps_dtl, io_tp_nm, cntr_uv, 날짜 fallback) 파싱 검증"""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"cont-yn": "N", "next-key": ""}
        mock_resp.json.return_value = {
            "acnt_ord_cntr_prps_dtl": [
                {
                    "ord_no": "0411072",
                    "stk_cd": "A033160",
                    "stk_nm": "엠케이전자",
                    "io_tp_nm": "현금매도 K",
                    "cntr_qty": "0000000237",
                    "cntr_uv": "0000010120",
                    "ord_qty": "0000000237",
                    "ord_uv": "0000010120",
                }
            ],
            "return_code": 0,
            "return_msg": "조회가 완료되었습니다",
        }
        mock_post.return_value = mock_resp

        trades = kiwoom_api.fetch_trade_history("20261228", "20261228", "63523834")

        # 필수 파라미터 dmst_stex_tp 포함 여부 확인
        sent_body = mock_post.call_args.kwargs["json"]
        self.assertEqual(sent_body["dmst_stex_tp"], "%")
        self.assertEqual(sent_body["ord_dt"], "20261228")
        self.assertEqual(sent_body["acnt_no"], "63523834")

        self.assertEqual(len(trades), 1)
        t = trades[0]
        self.assertEqual(t["date"], "2026-12-28")
        self.assertEqual(t["ticker"], "033160")
        self.assertEqual(t["name"], "엠케이전자")
        self.assertEqual(t["type"], "매도")
        self.assertEqual(t["qty"], 237)
        self.assertEqual(t["price"], 10120.0)
        self.assertEqual(t["amount"], 2398440)
        self.assertEqual(t["investment"], 239.8)
        self.assertEqual(t["ordno"], "0411072")
        self.assertEqual(t["account"], "63523834")

    @patch("kiwoom_api.time.sleep")
    @patch("kiwoom_api.requests.post")
    @patch("kiwoom_api.get_access_token", return_value="dummy_token")
    @patch(
        "kiwoom_api.get_account_config",
        return_value={
            "account": "63523834",
            "name": "키움6352",
            "app_key": "app",
            "secret_key": "sec",
            "account_pw": "",
        },
    )
    def test_kt00007_retries_on_429(
        self, _mock_cfg, _mock_tok, mock_post, _mock_sleep
    ):
        """429 Rate Limit 응답 시 재시도 후 정상 파싱하는지 검증"""
        resp_429 = MagicMock()
        resp_429.status_code = 429

        resp_200 = MagicMock()
        resp_200.status_code = 200
        resp_200.headers = {"cont-yn": "N", "next-key": ""}
        resp_200.json.return_value = {
            "acnt_ord_cntr_prps_dtl": [
                {
                    "ord_no": "0001",
                    "stk_cd": "A005930",
                    "stk_nm": "삼성전자",
                    "io_tp_nm": "현금매수",
                    "cntr_qty": "10",
                    "cntr_uv": "70000",
                }
            ],
            "return_code": 0,
        }
        mock_post.side_effect = [resp_429, resp_200]

        trades = kiwoom_api.fetch_trade_history("20261228", "20261228", "63523834")
        self.assertEqual(mock_post.call_count, 2)
        self.assertEqual(len(trades), 1)
        self.assertEqual(trades[0]["type"], "매수")
        self.assertEqual(trades[0]["qty"], 10)
        self.assertEqual(trades[0]["price"], 70000.0)


if __name__ == "__main__":
    unittest.main()
