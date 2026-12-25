/**
 * 탐구생활 신호 검색 및 현재가 조회 로직 단위 테스트
 * 실행: node --test tests/test_investigation_signal.js
 */
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

function loadSignalFunctions() {
    const appPath = path.join(__dirname, '..', 'app.js');
    const source = fs.readFileSync(appPath, 'utf8');

<<<<<<< HEAD
    // 테스트 대상 블록 추출 (getLocalDateStr ~ filterSignalStocks 끝까지)
=======
>>>>>>> main
    const startMarker = '// ── 신호 계산: 목표일 경과 / 목표가 도달 여부 ──';
    const endMarker = '/**\n * 탐구생활 신규 종목 추가 준비';
    const endMarkerAlt = '/**\r\n * 탐구생활 신규 종목 추가 준비';
    const startIdx = source.indexOf(startMarker);
    let endIdx = source.indexOf(endMarker, startIdx);
    if (endIdx === -1) {
        endIdx = source.indexOf(endMarkerAlt, startIdx);
    }
    if (startIdx === -1 || endIdx === -1) {
        throw new Error(`테스트 대상 코드 블록을 찾지 못했습니다. start=${startIdx}, end=${endIdx}`);
    }

    const snippet = source.slice(startIdx, endIdx);

    const storage = new Map();
    const toasts = [];
    const renderedCalls = [];
    let selectedRow = null;
    let editFocused = false;
    let fetchHandler = async () => ({ ok: true, json: async () => ({}) });

    const sandbox = {
        console,
        Date,
        Math,
        JSON,
        Set,
        Object,
        Array,
        String,
        Number,
        parseInt,
        parseFloat,
        isNaN,
        Promise,
        API: 'http://localhost:5000/api',
        IS_GITHUB_PAGES: false,
        window: {},
        localStorage: {
            getItem: (k) => (storage.has(k) ? storage.get(k) : null),
            setItem: (k, v) => storage.set(k, String(v)),
            removeItem: (k) => storage.delete(k),
        },
        document: {
            getElementById: () => ({ innerHTML: '' }),
        },
        currentData: null,
        isExplorationSheet: (name) => String(name || '').includes('탐구'),
        findStockColumnName: (cols) => cols.find((c) => String(c).includes('종목')) || '종목명',
        isInvestigationEditFormFocused: () => editFocused,
        showToast: (msg, type) => toasts.push({ msg, type }),
        renderInvestigationCards: (rows, cols, map) => renderedCalls.push({ rows, cols, map }),
        setSelectedInvestigationRow: (idx) => { selectedRow = idx; },
        fetch: (...args) => fetchHandler(...args),
    };
    sandbox.window = sandbox;

    vm.createContext(sandbox);
    vm.runInContext(snippet, sandbox);

    return {
        sandbox,
        storage,
        toasts,
        renderedCalls,
        getSelectedRow: () => selectedRow,
        setEditFocused: (v) => { editFocused = v; },
        setFetchHandler: (fn) => { fetchHandler = fn; },
    };
}

test('getLocalDateStr: 로컬 날짜 포맷(YYYY-MM-DD) 정확성 검증', () => {
    const { sandbox } = loadSignalFunctions();
<<<<<<< HEAD
    const d = new Date(2026, 11, 25, 0, 30, 0); // 로컬 시간 2026-12-25 00:30:00
=======
    const d = new Date(2026, 11, 25, 0, 30, 0);
>>>>>>> main
    assert.equal(sandbox.getLocalDateStr(d), '2026-12-25');
});

test('computeSignalStatus: 초기 진입 시 이미 목표가 이하인 종목도 즉시 포착하고 7일간 유지', () => {
    const { sandbox } = loadSignalFunctions();
    const cols = ['번호', '종목명', '목표일', '목표가'];
    const row = { 번호: 1, 종목명: '삼성전자', 목표일: '', 목표가: '70,000' };

    sandbox.window._investigationPrices = { 삼성전자: 68000 };
    sandbox.window._priceCrossTracker = {};

    const sig1 = sandbox.computeSignalStatus(row, cols);
    assert.equal(sig1.hasSignal, true);
    assert.equal(sig1.signalType, 'price');
    assert.ok(sandbox.window._priceCrossTracker['삼성전자'].crossedAt);

<<<<<<< HEAD
    // 8일 경과 시 만료
=======
>>>>>>> main
    const eightDaysAgo = new Date(Date.now() - 8 * 24 * 60 * 60 * 1000).toISOString();
    sandbox.window._priceCrossTracker['삼성전자'].crossedAt = eightDaysAgo;
    const sigExpired = sandbox.computeSignalStatus(row, cols);
    assert.equal(sigExpired.hasSignal, false);
});

test('computeSignalStatus: 취소선(~~종목명~~) 종목은 목표가/목표일 도달해도 신호 제외', () => {
    const { sandbox } = loadSignalFunctions();
    const cols = ['번호', '종목명', '목표일', '목표가'];
    const row = { 번호: 2, 종목명: '~~제외종목~~', 목표일: '2020-01-01', 목표가: '50000' };

    sandbox.window._investigationPrices = { 제외종목: 10000 };
    const sig = sandbox.computeSignalStatus(row, cols);
    assert.equal(sig.hasSignal, false);
    assert.equal(sig.signalType, null);
});

test('computeSignalStatus: 목표일 및 복합(both) 신호 판정', () => {
    const { sandbox } = loadSignalFunctions();
    const cols = ['번호', '종목명', '목표일', '목표가'];
    const todayStr = sandbox.getLocalDateStr();
    const row = { 번호: 3, 종목명: 'SK하이닉스', 목표일: todayStr, 목표가: '200000' };

    sandbox.window._investigationPrices = { SK하이닉스: 190000 };
    const sig = sandbox.computeSignalStatus(row, cols);
    assert.equal(sig.hasSignal, true);
    assert.equal(sig.signalType, 'both');
});

test('fetchInvestigationPrices: 취소선 제외 및 늦게 도착한 정적 가격이 실시간 가격을 덮어쓰지 않음', async () => {
    const { sandbox, setFetchHandler } = loadSignalFunctions();
    sandbox.currentData = {
        current_sheet: '탐구생활',
        columns: ['번호', '종목명', '목표일', '목표가'],
        data: [
            { 번호: 1, 종목명: '삼성전자', 목표일: '', 목표가: '70000' },
            { 번호: 2, 종목명: '~~취소종목~~', 목표일: '', 목표가: '10000' },
            { 번호: 3, 종목명: '목표가없음', 목표일: '', 목표가: '' },
        ],
    };

    let requestedNames = null;
    let resolveStatic;
    const delayedStaticPromise = new Promise((resolve) => {
        resolveStatic = resolve;
    });

    setFetchHandler(async (url, opts) => {
        if (String(url).includes('/batch-current-prices')) {
            requestedNames = JSON.parse(opts.body).names;
            return {
                ok: true,
                json: async () => ({ success: true, prices: { 삼성전자: 65000 } }),
            };
        }
        if (String(url).includes('moving_averages.json')) {
            return delayedStaticPromise;
        }
        return { ok: true, json: async () => ({ prices: {} }) };
    });

    await sandbox.fetchInvestigationPrices(true);
    assert.deepEqual(requestedNames, ['삼성전자']);
    assert.equal(sandbox.window._investigationPrices['삼성전자'], 65000);

<<<<<<< HEAD
    // 실시간 완료 이후 늦게 정적 파일 응답이 도착해도 65000원을 덮어쓰지 않아야 함
=======
>>>>>>> main
    resolveStatic({
        ok: true,
        json: async () => ({ 삼성전자: { current: 99999 } }),
    });
    await new Promise((r) => setTimeout(r, 20));
    assert.equal(sandbox.window._investigationPrices['삼성전자'], 65000);
});

test('filterSignalStocks: 버튼 클릭 시 최신 현재가를 재조회하여 신호 목록 갱신', async () => {
    const { sandbox, renderedCalls, setFetchHandler } = loadSignalFunctions();
    sandbox.currentData = {
        current_sheet: '탐구생활',
        columns: ['번호', '종목명', '목표일', '목표가'],
        data: [
            { 번호: 1, 종목명: '삼성전자', 목표일: '', 목표가: '70000' },
        ],
    };
<<<<<<< HEAD
    // 초기 캐시는 목표가 이상(75000) -> 1차 렌더링 시 0건
=======
>>>>>>> main
    sandbox.window._investigationPrices = { 삼성전자: 75000 };

    setFetchHandler(async (url) => {
        if (String(url).includes('/batch-current-prices')) {
            return {
                ok: true,
                json: async () => ({ success: true, prices: { 삼성전자: 69000 } }),
            };
        }
        return { ok: true, json: async () => ({}) };
    });

    sandbox.filterSignalStocks(false);
<<<<<<< HEAD
    // 1차 즉시 렌더링(0건)
    assert.equal(renderedCalls.length, 1);
    assert.equal(renderedCalls[0].rows.length, 0);

    // 백그라운드 fetchInvestigationPrices(true) 완료 대기
    await new Promise((r) => setTimeout(r, 30));

    // 2차 자동 갱신 렌더링(69000 <= 70000 으로 1건 포착)
=======
    assert.equal(renderedCalls.length, 1);
    assert.equal(renderedCalls[0].rows.length, 0);

    await new Promise((r) => setTimeout(r, 30));

>>>>>>> main
    assert.equal(renderedCalls.length, 2);
    assert.equal(renderedCalls[1].rows.length, 1);
    assert.equal(renderedCalls[1].rows[0]['종목명'], '삼성전자');
});
