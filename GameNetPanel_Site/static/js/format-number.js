/* ============================================================
   فرمت سراسری اعداد سه‌رقمی
   - فقط input هایی با data-thousand را فرمت می‌کند
   - متن‌های عددی صفحه را هم با کاما جدا می‌کند
   ============================================================ */

(function () {
    'use strict';

    /* ---------- تبدیل به رشته با کاما ---------- */
    function toThousands(value) {
        if (value === null || value === undefined || value === '') return '';
        const cleaned = String(value).replace(/[^\d-]/g, '');
        if (cleaned === '' || cleaned === '-') return cleaned;
        const isNegative = cleaned.startsWith('-');
        const digits = cleaned.replace('-', '');
        const withComma = digits.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        return (isNegative ? '-' : '') + withComma;
    }

    /* ---------- فرمت متن‌های عددی صفحه ---------- */
    function formatAllTextNumbers(root) {
        root = root || document;
        const walker = document.createTreeWalker(
            root,
            NodeFilter.SHOW_TEXT,
            {
                acceptNode: function (node) {
                    if (!/\d{4,}/.test(node.nodeValue)) return NodeFilter.FILTER_REJECT;
                    const parent = node.parentElement;
                    if (!parent) return NodeFilter.FILTER_REJECT;
                    const tag = parent.tagName.toLowerCase();
                    if (['script', 'style', 'textarea', 'input', 'select', 'option'].includes(tag)) {
                        return NodeFilter.FILTER_REJECT;
                    }
                    return NodeFilter.FILTER_ACCEPT;
                }
            }
        );
        const nodes = [];
        let n;
        while ((n = walker.nextNode())) nodes.push(n);
        nodes.forEach(function (node) {
            node.nodeValue = node.nodeValue.replace(/\b\d{4,}\b/g, function (m) {
                return toThousands(m);
            });
        });
    }

    /* ---------- فرمت یک input ---------- */
    function attachInputFormatting(input) {
        if (input.dataset.thousandAttached === '1') return;
        input.dataset.thousandAttached = '1';

        if (input.value) input.value = toThousands(input.value);

        input.addEventListener('input', function () {
            const start = input.selectionStart;
            const oldLen = input.value.length;
            input.value = toThousands(input.value);
            const newLen = input.value.length;
            const newPos = start + (newLen - oldLen);
            try {
                input.setSelectionRange(newPos, newPos);
            } catch (e) {
            }
        });

        input.addEventListener('blur', function () {
            input.value = toThousands(input.value);
        });
    }

    /* ---------- راه‌اندازی ---------- */
    function init() {
        document.querySelectorAll('input[data-thousand]').forEach(function (input) {
            if (input.readOnly || input.disabled) return;
            if (input.type === 'number') {
                input.type = 'text';
                input.inputMode = 'numeric';
            }
            attachInputFormatting(input);
        });
        formatAllTextNumbers(document);
    }

    /* ---------- MutationObserver ---------- */
    function observe() {
        const observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (m) {
                m.addedNodes.forEach(function (node) {
                    if (node.nodeType !== 1) return;
                    if (node.tagName === 'INPUT' && node.hasAttribute('data-thousand')) {
                        if (node.type === 'number') {
                            node.type = 'text';
                            node.inputMode = 'numeric';
                        }
                        attachInputFormatting(node);
                    }
                    if (node.querySelectorAll) {
                        node.querySelectorAll('input[data-thousand]').forEach(function (input) {
                            if (input.type === 'number') {
                                input.type = 'text';
                                input.inputMode = 'numeric';
                            }
                            attachInputFormatting(input);
                        });
                    }
                    formatAllTextNumbers(node);
                });
            });
        });
        observer.observe(document.body, {childList: true, subtree: true});
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function () {
            init();
            observe();
        });
    } else {
        init();
        observe();
    }

    window.toThousands = toThousands;
    window.formatAllTextNumbers = formatAllTextNumbers;
})();