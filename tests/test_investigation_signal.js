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

    // 테스트 대상 블록 추출 (getLocalDateStr ~ filterSignalStocks 끝까지)
    const startMarker = '// ── 신호 계산: 목표일 경과 / 목표가 도달 여부 ──';
    const endMarker = 'async function prepareNewInvestigationRow()';
    const startIdx = source.indexOf(startMarker);
    const endIdx = source.indexOf(endMarker, startIdx);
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
    const d = new Date(2026, 11, 25, 0, 30, 0);
    assert.equal(sandbox.getLocalDateStr(d), '2026-12-25');
});

test('computeSignalStatus: 모바일과 동일하게 현재가가 목표가 이하이면 즉시 신호 포착 (목표가 초과 시 미포착)', () => {
    const { sandbox } = loadSignalFunctions();
    const cols = ['번호', '종목명', '목표일', '목표가'];
    const row = { 번호: 1, 종목명: '이노션', 목표일: '', 목표가: '18,000' };

    sandbox.window._investigationPrices = { 이노션: 17000 };
    const sigBelow = sandbox.computeSignalStatus(row, cols);
    assert.equal(sigBelow.hasSignal, true);
    assert.equal(sigBelow.signalType, 'price');

    sandbox.window._investigationPrices = { 이노션: 18000 };
    const sigEqual = sandbox.computeSignalStatus(row, cols);
    assert.equal(sigEqual.hasSignal, true);
    assert.equal(sigEqual.signalType, 'price');

    sandbox.window._investigationPrices = { 이노션: 19000 };
    const sigAbove = sandbox.computeSignalStatus(row, cols);
    assert.equal(sigAbove.hasSignal, false);
    assert.equal(sigAbove.signalType, null);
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
    assert.equal(renderedCalls.length, 1);
    assert.equal(renderedCalls[0].rows.length, 0);

    await new Promise((r) => setTimeout(r, 30));

    assert.equal(renderedCalls.length, 2);
    assert.equal(renderedCalls[1].rows.length, 1);
    assert.equal(renderedCalls[1].rows[0]['종목명'], '삼성전자');
});
