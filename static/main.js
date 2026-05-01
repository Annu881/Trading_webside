document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('orderForm');
    const orderType = document.getElementById('order_type');
    const priceGroup = document.getElementById('priceGroup');
    const stopPriceGroup = document.getElementById('stopPriceGroup');
    const priceInput = document.getElementById('price');
    const stopPriceInput = document.getElementById('stop_price');
    const submitBtn = document.getElementById('submitBtn');
    const spinner = document.getElementById('spinner');
    const resultsContent = document.getElementById('resultsContent');

    const sideRadios = document.querySelectorAll('input[name="side"]');

    // Dynamic field toggling based on order type
    orderType.addEventListener('change', (e) => {
        const type = e.target.value;

        if (type === 'MARKET') {
            priceGroup.style.display = 'none';
            stopPriceGroup.style.display = 'none';
            priceInput.removeAttribute('required');
            stopPriceInput.removeAttribute('required');
            priceInput.value = '';
            stopPriceInput.value = '';
        } else if (type === 'LIMIT') {
            priceGroup.style.display = 'flex';
            stopPriceGroup.style.display = 'none';
            priceInput.setAttribute('required', 'true');
            stopPriceInput.removeAttribute('required');
            stopPriceInput.value = '';
        } else if (type === 'STOP_MARKET') {
            priceGroup.style.display = 'none';
            stopPriceGroup.style.display = 'flex';
            priceInput.removeAttribute('required');
            stopPriceInput.setAttribute('required', 'true');
            priceInput.value = '';
        }
    });

    // Update button color based on BUY/SELL side
    sideRadios.forEach(radio => {
        radio.addEventListener('change', (e) => {
            if (e.target.value === 'SELL') {
                submitBtn.classList.add('is-sell');
            } else {
                submitBtn.classList.remove('is-sell');
            }
        });
    });

    // Form submission
    form.addEventListener('submit', async (e) => {
        e.preventDefault();

        // UI Loading state
        submitBtn.disabled = true;
        spinner.style.display = 'block';

        // Build payload
        const formData = new FormData(form);
        const payload = Object.fromEntries(formData.entries());
        payload.dry_run = document.getElementById('dryRunToggle').checked;

        // Filter out empty optional fields
        if (!payload.price) delete payload.price;
        if (!payload.stop_price) delete payload.stop_price;

        try {
            const response = await fetch('/api/place_order', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();
            renderResult(data);
        } catch (error) {
            renderResult({
                status: 'error',
                message: 'Network connection failed. Make sure the Flask backend is running.'
            });
        } finally {
            submitBtn.disabled = false;
            spinner.style.display = 'none';
        }
    });

    function renderResult(data) {
        resultsContent.classList.remove('empty');

        if (data.status === 'success') {
            const res = data.data;
            const badgeClass = data.dry_run ? 'badge-dryrun' : 'badge-success';
            const badgeText = data.dry_run ? 'DRY-RUN SIMULATION' : 'ORDER SUCCESS';

            // Format time
            const dateStr = res.updateTime ? new Date(res.updateTime).toLocaleTimeString() : new Date().toLocaleTimeString();

            resultsContent.innerHTML = `
                <div class="result-card">
                    <div class="result-badge ${badgeClass}">${badgeText}</div>
                    
                    <div class="detail-row">
                        <span class="detail-label">Symbol</span>
                        <span class="detail-value" style="color: #Eaecef;">${res.symbol}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Side</span>
                        <span class="detail-value" style="color: ${res.side === 'BUY' ? 'var(--buy-color)' : 'var(--sell-color)'};">${res.side}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Type</span>
                        <span class="detail-value">${res.type}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Order ID</span>
                        <span class="detail-value">${res.orderId || 'N/A'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Status</span>
                        <span class="detail-value">${res.status}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Orig Qty</span>
                        <span class="detail-value">${res.origQty}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Executed Qty</span>
                        <span class="detail-value">${res.executedQty || '0'}</span>
                    </div>
                    <div class="detail-row">
                        <span class="detail-label">Avg Price</span>
                        <span class="detail-value">${parseFloat(res.avgPrice) > 0 ? res.avgPrice : (res.price || 'Market')}</span>
                    </div>
                    <div class="detail-row" style="margin-top: 10px; border-top: 1px solid var(--panel-border); padding-top: 10px; font-size: 0.8rem;">
                        <span class="detail-label">Time</span>
                        <span class="detail-value" style="color: var(--text-muted);">${dateStr}</span>
                    </div>
                </div>
            `;
        } else {
            resultsContent.innerHTML = `
                <div class="result-card" style="border-color: rgba(246, 70, 93, 0.3);">
                    <div class="result-badge badge-error">ORDER FAILED</div>
                    <div class="error-message">
                        <strong>Error:</strong><br>
                        ${data.message}
                    </div>
                </div>
            `;
        }
    }
});
