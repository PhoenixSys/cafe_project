function showToast(message, duration) {
    duration = duration || 3200;
    var root = document.getElementById('toast-root');
    if (!root) {
        alert(message);
        return;
    }
    var el = document.createElement('div');
    el.className = 'toast';
    el.textContent = message;
    root.appendChild(el);
    setTimeout(function () {
        el.style.opacity = '0';
        el.style.transition = 'opacity 0.3s';
        setTimeout(function () { el.remove(); }, 320);
    }, duration);
}

function changeQty(itemId, delta) {
    var input = document.getElementById('qty-' + itemId);
    if (!input) return;
    var val = parseInt(input.value, 10) || 1;
    val += delta;
    if (val < 1) val = 1;
    input.value = val;
    updateAddButton(itemId);
}

function updateAddButton(itemId) {
    var input = document.getElementById('qty-' + itemId);
    var btn = document.getElementById('add-btn-' + itemId);
    if (!input || !btn) return;
    var qty = input.value;
    btn.textContent = 'افزودن ' + qty + ' عدد به سبد';
}

function addToCart(itemId) {
    var input = document.getElementById('qty-' + itemId);
    var qty = input ? input.value : 1;
    fetch('/cart/add/' + itemId + '/?quantity=' + qty)
        .then(function (r) { return r.json(); })
        .then(function (data) {
            if (data.success) {
                showToast('به سبد اضافه شد');
            } else {
                showToast(data.error || 'خطا');
            }
        })
        .catch(function () { showToast('خطای شبکه'); });
}

function cartChangeQty(itemId, delta) {
    var input = document.getElementById('cart-qty-' + itemId);
    if (!input) return;
    var val = parseInt(input.value, 10) || 0;
    val += delta;
    if (val < 0) val = 0;
    input.value = val;
    sendCartUpdate(itemId, val);
}

function cartUpdateQty(itemId) {
    var input = document.getElementById('cart-qty-' + itemId);
    if (!input) return;
    var val = parseInt(input.value, 10) || 0;
    if (val < 0) val = 0;
    input.value = val;
    sendCartUpdate(itemId, val);
}

function sendCartUpdate(itemId, quantity) {
    fetch('/cart/update/' + itemId + '/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ quantity: quantity })
    })
        .then(function (r) { return r.json(); })
        .then(function (data) {
            if (data.success) {
                updateCartTotals();
            }
        });
}

function removeFromCart(itemId) {
    if (confirm('آیتم حذف شود؟')) {
        fetch('/cart/remove/' + itemId + '/')
            .then(function () { window.location.reload(); });
    }
}

function updateCartTotals() {
    var total = 0;
    var rows = document.querySelectorAll('#cart-items tr');
    rows.forEach(function (row) {
        var itemId = row.id.replace('cart-row-', '');
        var qtyInput = document.getElementById('cart-qty-' + itemId);
        if (!qtyInput) return;
        var qty = parseInt(qtyInput.value, 10) || 0;
        var unitCell = row.querySelector('.unit-price');
        if (!unitCell) return;
        var unitPrice = parseInt(unitCell.innerText.replace(/,/g, ''), 10) || 0;
        var subtotal = qty * unitPrice;
        var subEl = document.getElementById('subtotal-' + itemId);
        if (subEl) subEl.innerText = subtotal.toLocaleString('fa-IR');
        total += subtotal;
        if (qty === 0) {
            row.remove();
        }
    });
    var totalEl = document.getElementById('total-price');
    if (totalEl) totalEl.innerText = total.toLocaleString('fa-IR');
}

function getCookie(name) {
    var cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        var cookies = document.cookie.split(';');
        for (var i = 0; i < cookies.length; i++) {
            var cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function addToFav(itemId) {
    fetch('/favorites/add/' + itemId + '/')
        .then(function (r) { return r.json(); })
        .then(function (data) {
            if (data.success) {
                showToast('به علاقه‌مندی‌ها اضافه شد');
            }
        });
}
