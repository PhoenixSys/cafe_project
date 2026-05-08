// --- تغییر تعداد در صفحه منو ---
function changeQty(itemId, delta) {
    const input = document.getElementById('qty-' + itemId);
    let val = parseInt(input.value) || 1;
    val += delta;
    if (val < 1) val = 1;
    input.value = val;
    updateAddButton(itemId);
}

function updateAddButton(itemId) {
    const qty = document.getElementById('qty-' + itemId).value;
    const btn = document.getElementById('add-btn-' + itemId);
    btn.textContent = '➕ افزودن ' + qty + ' عدد به سبد';
}

// --- افزودن به سبد با تعداد انتخاب‌شده ---
function addToCart(itemId) {
    const qty = document.getElementById('qty-' + itemId).value;
    fetch('/cart/add/' + itemId + '/?quantity=' + qty)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('به سبد اضافه شد');
            } else {
                alert('خطا: ' + (data.error || ''));
            }
        });
}

// --- تغییر تعداد در سبد خرید با دکمه + و - ---
function cartChangeQty(itemId, delta) {
    const input = document.getElementById('cart-qty-' + itemId);
    let val = parseInt(input.value) || 0;
    val += delta;
    if (val < 0) val = 0;
    input.value = val;
    sendCartUpdate(itemId, val);
}

// --- وقتی کاربر مستقیماً عدد را در سبد تغییر می‌دهد ---
function cartUpdateQty(itemId) {
    const input = document.getElementById('cart-qty-' + itemId);
    let val = parseInt(input.value) || 0;
    if (val < 0) val = 0;
    input.value = val;
    sendCartUpdate(itemId, val);
}

// --- ارسال درخواست به‌روزرسانی تعداد به سرور ---
function sendCartUpdate(itemId, quantity) {
    fetch('/cart/update/' + itemId + '/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({ quantity: quantity })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            updateCartTotals();
        }
    });
}

// --- حذف کامل یک آیتم از سبد (با تایید) ---
function removeFromCart(itemId) {
    if (confirm('آیتم حذف شود؟')) {
        fetch('/cart/remove/' + itemId + '/')
            .then(() => window.location.reload());
    }
}

// --- به‌روزرسانی جمع جزء و کل بعد از تغییر تعداد ---
function updateCartTotals() {
    let total = 0;
    document.querySelectorAll('#cart-items tr').forEach(row => {
        const itemId = row.id.replace('cart-row-', '');
        const qty = parseInt(document.getElementById('cart-qty-' + itemId).value) || 0;
        const unitPrice = parseInt(row.querySelector('.unit-price').innerText);
        const subtotal = qty * unitPrice;
        document.getElementById('subtotal-' + itemId).innerText = subtotal;
        total += subtotal;
        if (qty === 0) {
            row.remove();
        }
    });
    document.getElementById('total-price').innerText = total;
}

// --- گرفتن CSRF Token ---
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// --- علاقه‌مندی ---
function addToFav(itemId) {
    fetch('/favorites/add/' + itemId + '/')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                alert('به علاقه‌مندی‌ها اضافه شد');
            }
        });
}