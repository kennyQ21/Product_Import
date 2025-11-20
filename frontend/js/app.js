// Product Importer Frontend Application

// Global state
let currentPage = 1;
let currentPageSize = 50;
let pollingInterval = null;

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    checkApiConnection();
    setupEventListeners();
    loadProducts();
    loadWebhooks();
});

// Check API connection
async function checkApiConnection() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const statusEl = document.getElementById('api-status');
        if (response.ok) {
            statusEl.innerHTML = '<i class="bi bi-circle-fill text-success"></i> API Connected';
        } else {
            statusEl.innerHTML = '<i class="bi bi-circle-fill text-danger"></i> API Error';
        }
    } catch (error) {
        document.getElementById('api-status').innerHTML = '<i class="bi bi-circle-fill text-danger"></i> API Offline';
        console.error('API connection error:', error);
    }
}

// Setup event listeners
function setupEventListeners() {
    document.getElementById('uploadForm').addEventListener('submit', handleFileUpload);
    
    // Tab change listeners
    document.getElementById('products-tab').addEventListener('shown.bs.tab', () => loadProducts());
    document.getElementById('webhooks-tab').addEventListener('shown.bs.tab', () => loadWebhooks());
}

// ============= UPLOAD FUNCTIONALITY =============

async function handleFileUpload(e) {
    e.preventDefault();
    
    const fileInput = document.getElementById('csvFile');
    const file = fileInput.files[0];
    
    if (!file) {
        showAlert('Please select a file', 'danger');
        return;
    }
    
    if (!file.name.endsWith('.csv')) {
        showAlert('Please select a CSV file', 'danger');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    // Disable upload button
    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Uploading...';
    
    // Show progress section
    document.getElementById('progressSection').style.display = 'block';
    document.getElementById('uploadAlert').style.display = 'none';
    
    try {
        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok) {
            startProgressPolling(data.task_id);
        } else {
            throw new Error(data.detail || 'Upload failed');
        }
    } catch (error) {
        console.error('Upload error:', error);
        showAlert(`Upload failed: ${error.message}`, 'danger');
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="bi bi-upload"></i> Upload and Process';
    }
}

function startProgressPolling(taskId) {
    updateProgress(0, 'Processing...', '');
    
    pollingInterval = setInterval(async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/upload/status/${taskId}`);
            const data = await response.json();
            
            if (data.status === 'PROCESSING') {
                const message = data.message || 'Processing...';
                const details = data.total ? `${data.current?.toLocaleString()} of ${data.total?.toLocaleString()} rows` : '';
                updateProgress(data.progress || 0, message, details);
            } else if (data.status === 'SUCCESS') {
                updateProgress(100, 'Import completed successfully!', '');
                clearInterval(pollingInterval);
                showAlert(data.message || 'Import completed successfully!', 'success');
                resetUploadForm();
                // Refresh products list if on that tab
                if (document.getElementById('products-tab').classList.contains('active')) {
                    loadProducts();
                }
            } else if (data.status === 'FAILURE') {
                clearInterval(pollingInterval);
                showAlert(`Import failed: ${data.error || 'Unknown error'}`, 'danger');
                resetUploadForm();
            }
        } catch (error) {
            console.error('Polling error:', error);
            clearInterval(pollingInterval);
            showAlert('Error checking import status', 'danger');
            resetUploadForm();
        }
    }, 2000); // Poll every 2 seconds
}

function updateProgress(percent, message, details) {
    const progressBar = document.getElementById('progressBar');
    progressBar.style.width = `${percent}%`;
    progressBar.textContent = `${Math.round(percent)}%`;
    
    document.getElementById('progressMessage').textContent = message;
    document.getElementById('progressDetails').textContent = details;
    
    if (percent === 100) {
        progressBar.classList.remove('progress-bar-animated');
        progressBar.classList.add('bg-success');
    }
}

function resetUploadForm() {
    const uploadBtn = document.getElementById('uploadBtn');
    uploadBtn.disabled = false;
    uploadBtn.innerHTML = '<i class="bi bi-upload"></i> Upload and Process';
    document.getElementById('csvFile').value = '';
}

function showAlert(message, type) {
    const alertDiv = document.getElementById('uploadAlert');
    alertDiv.className = `alert alert-${type}`;
    alertDiv.textContent = message;
    alertDiv.style.display = 'block';
    
    if (type === 'success') {
        setTimeout(() => {
            alertDiv.style.display = 'none';
        }, 5000);
    }
}

// ============= PRODUCTS FUNCTIONALITY =============

async function loadProducts(page = 1) {
    currentPage = page;
    const tbody = document.getElementById('productsTableBody');
    tbody.innerHTML = '<tr><td colspan="5" class="text-center"><div class="spinner-border spinner-border-sm"></div> Loading...</td></tr>';
    
    // Get filter values
    const sku = document.getElementById('filterSku')?.value || '';
    const name = document.getElementById('filterName')?.value || '';
    const isActive = document.getElementById('filterActive')?.value || '';
    
    // Build query params
    const params = new URLSearchParams({
        page: currentPage,
        page_size: currentPageSize
    });
    
    if (sku) params.append('sku', sku);
    if (name) params.append('name', name);
    if (isActive) params.append('is_active', isActive);
    
    try {
        const response = await fetch(`${API_BASE_URL}/products?${params}`);
        const data = await response.json();
        
        if (response.ok) {
            renderProducts(data.items);
            renderPagination(data.page, data.total_pages, data.total);
        } else {
            throw new Error(data.detail || 'Failed to load products');
        }
    } catch (error) {
        console.error('Load products error:', error);
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-danger">Error loading products: ${error.message}</td></tr>`;
    }
}

function renderProducts(products) {
    const tbody = document.getElementById('productsTableBody');
    
    if (products.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="text-center text-muted">No products found</td></tr>';
        return;
    }
    
    tbody.innerHTML = products.map(product => `
        <tr>
            <td><code>${escapeHtml(product.sku)}</code></td>
            <td>${escapeHtml(product.name)}</td>
            <td class="text-truncate-custom">${escapeHtml(product.description || '-')}</td>
            <td>
                <span class="badge bg-${product.is_active ? 'success' : 'secondary'}">
                    ${product.is_active ? 'Active' : 'Inactive'}
                </span>
            </td>
            <td>
                <button class="btn btn-sm btn-primary" onclick="editProduct(${product.id})">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deleteProduct(${product.id}, '${escapeHtml(product.sku)}')">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function renderPagination(currentPage, totalPages, totalItems) {
    const paginationEl = document.getElementById('pagination');
    
    if (totalPages <= 1) {
        paginationEl.innerHTML = '';
        return;
    }
    
    let html = `
        <li class="page-item ${currentPage === 1 ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadProducts(${currentPage - 1}); return false;">Previous</a>
        </li>
    `;
    
    // Show max 5 page numbers
    const startPage = Math.max(1, currentPage - 2);
    const endPage = Math.min(totalPages, currentPage + 2);
    
    for (let i = startPage; i <= endPage; i++) {
        html += `
            <li class="page-item ${i === currentPage ? 'active' : ''}">
                <a class="page-link" href="#" onclick="loadProducts(${i}); return false;">${i}</a>
            </li>
        `;
    }
    
    html += `
        <li class="page-item ${currentPage === totalPages ? 'disabled' : ''}">
            <a class="page-link" href="#" onclick="loadProducts(${currentPage + 1}); return false;">Next</a>
        </li>
    `;
    
    html += `<li class="page-item disabled"><span class="page-link">Total: ${totalItems}</span></li>`;
    
    paginationEl.innerHTML = html;
}

function clearFilters() {
    document.getElementById('filterSku').value = '';
    document.getElementById('filterName').value = '';
    document.getElementById('filterActive').value = '';
    loadProducts();
}

function showCreateProductModal() {
    document.getElementById('productModalTitle').textContent = 'Create Product';
    document.getElementById('productId').value = '';
    document.getElementById('productSku').value = '';
    document.getElementById('productName').value = '';
    document.getElementById('productDescription').value = '';
    document.getElementById('productActive').checked = true;
    document.getElementById('productSku').readOnly = false;
    
    const modal = new bootstrap.Modal(document.getElementById('productModal'));
    modal.show();
}

async function editProduct(id) {
    try {
        const response = await fetch(`${API_BASE_URL}/products/${id}`);
        const product = await response.json();
        
        if (response.ok) {
            document.getElementById('productModalTitle').textContent = 'Edit Product';
            document.getElementById('productId').value = product.id;
            document.getElementById('productSku').value = product.sku;
            document.getElementById('productName').value = product.name;
            document.getElementById('productDescription').value = product.description || '';
            document.getElementById('productActive').checked = product.is_active;
            document.getElementById('productSku').readOnly = true;
            
            const modal = new bootstrap.Modal(document.getElementById('productModal'));
            modal.show();
        }
    } catch (error) {
        alert(`Failed to load product: ${error.message}`);
    }
}

async function saveProduct() {
    const id = document.getElementById('productId').value;
    const productData = {
        sku: document.getElementById('productSku').value,
        name: document.getElementById('productName').value,
        description: document.getElementById('productDescription').value || null,
        is_active: document.getElementById('productActive').checked
    };
    
    try {
        const url = id ? `${API_BASE_URL}/products/${id}` : `${API_BASE_URL}/products`;
        const method = id ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(productData)
        });
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
            loadProducts(currentPage);
        } else {
            const error = await response.json();
            alert(`Failed to save product: ${error.detail}`);
        }
    } catch (error) {
        alert(`Failed to save product: ${error.message}`);
    }
}

async function deleteProduct(id, sku) {
    if (!confirm(`Are you sure you want to delete product "${sku}"?`)) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/products/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadProducts(currentPage);
        } else {
            throw new Error('Failed to delete product');
        }
    } catch (error) {
        alert(`Failed to delete product: ${error.message}`);
    }
}

async function deleteAllProducts() {
    if (!confirm('⚠️ WARNING: Are you sure you want to delete ALL products? This action cannot be undone!')) {
        return;
    }
    
    if (!confirm('This will permanently delete all products. Please confirm again.')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/products`, {
            method: 'DELETE'
        });
        
        const data = await response.json();
        
        if (response.ok) {
            alert(data.message);
            loadProducts();
        } else {
            throw new Error(data.detail || 'Failed to delete products');
        }
    } catch (error) {
        alert(`Failed to delete products: ${error.message}`);
    }
}

// ============= WEBHOOKS FUNCTIONALITY =============

async function loadWebhooks() {
    const tbody = document.getElementById('webhooksTableBody');
    tbody.innerHTML = '<tr><td colspan="4" class="text-center"><div class="spinner-border spinner-border-sm"></div> Loading...</td></tr>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/webhooks`);
        const webhooks = await response.json();
        
        if (response.ok) {
            renderWebhooks(webhooks);
        } else {
            throw new Error('Failed to load webhooks');
        }
    } catch (error) {
        console.error('Load webhooks error:', error);
        tbody.innerHTML = `<tr><td colspan="4" class="text-center text-danger">Error loading webhooks: ${error.message}</td></tr>`;
    }
}

function renderWebhooks(webhooks) {
    const tbody = document.getElementById('webhooksTableBody');
    
    if (webhooks.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No webhooks configured</td></tr>';
        return;
    }
    
    tbody.innerHTML = webhooks.map(webhook => `
        <tr>
            <td class="text-truncate-custom">
                <a href="${escapeHtml(webhook.url)}" target="_blank" rel="noopener">${escapeHtml(webhook.url)}</a>
            </td>
            <td><code>${escapeHtml(webhook.event_type)}</code></td>
            <td>
                <span class="badge bg-${webhook.is_active ? 'success' : 'secondary'}">
                    ${webhook.is_active ? 'Active' : 'Inactive'}
                </span>
            </td>
            <td>
                <button class="btn btn-sm btn-info" onclick="testWebhook(${webhook.id})">
                    <i class="bi bi-lightning"></i> Test
                </button>
                <button class="btn btn-sm btn-primary" onclick="editWebhook(${webhook.id})">
                    <i class="bi bi-pencil"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deleteWebhook(${webhook.id})">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

function showCreateWebhookModal() {
    document.getElementById('webhookModalTitle').textContent = 'Create Webhook';
    document.getElementById('webhookId').value = '';
    document.getElementById('webhookUrl').value = '';
    document.getElementById('webhookEventType').value = 'product.created';
    document.getElementById('webhookDescription').value = '';
    document.getElementById('webhookActive').checked = true;
    
    const modal = new bootstrap.Modal(document.getElementById('webhookModal'));
    modal.show();
}

async function editWebhook(id) {
    try {
        const response = await fetch(`${API_BASE_URL}/webhooks/${id}`);
        const webhook = await response.json();
        
        if (response.ok) {
            document.getElementById('webhookModalTitle').textContent = 'Edit Webhook';
            document.getElementById('webhookId').value = webhook.id;
            document.getElementById('webhookUrl').value = webhook.url;
            document.getElementById('webhookEventType').value = webhook.event_type;
            document.getElementById('webhookDescription').value = webhook.description || '';
            document.getElementById('webhookActive').checked = webhook.is_active;
            
            const modal = new bootstrap.Modal(document.getElementById('webhookModal'));
            modal.show();
        }
    } catch (error) {
        alert(`Failed to load webhook: ${error.message}`);
    }
}

async function saveWebhook() {
    const id = document.getElementById('webhookId').value;
    const webhookData = {
        url: document.getElementById('webhookUrl').value,
        event_type: document.getElementById('webhookEventType').value,
        description: document.getElementById('webhookDescription').value || null,
        is_active: document.getElementById('webhookActive').checked
    };
    
    try {
        const url = id ? `${API_BASE_URL}/webhooks/${id}` : `${API_BASE_URL}/webhooks`;
        const method = id ? 'PUT' : 'POST';
        
        const response = await fetch(url, {
            method: method,
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(webhookData)
        });
        
        if (response.ok) {
            bootstrap.Modal.getInstance(document.getElementById('webhookModal')).hide();
            loadWebhooks();
        } else {
            const error = await response.json();
            alert(`Failed to save webhook: ${error.detail}`);
        }
    } catch (error) {
        alert(`Failed to save webhook: ${error.message}`);
    }
}

async function deleteWebhook(id) {
    if (!confirm('Are you sure you want to delete this webhook?')) {
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/webhooks/${id}`, {
            method: 'DELETE'
        });
        
        if (response.ok) {
            loadWebhooks();
        } else {
            throw new Error('Failed to delete webhook');
        }
    } catch (error) {
        alert(`Failed to delete webhook: ${error.message}`);
    }
}

async function testWebhook(id) {
    const btn = event.target.closest('button');
    const originalHtml = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/webhooks/${id}/test`, {
            method: 'POST'
        });
        
        const result = await response.json();
        
        if (result.success) {
            alert(`✅ Webhook test successful!\n\nStatus Code: ${result.status_code}\nResponse Time: ${result.response_time}s`);
        } else {
            alert(`❌ Webhook test failed!\n\n${result.message}`);
        }
    } catch (error) {
        alert(`Failed to test webhook: ${error.message}`);
    } finally {
        btn.disabled = false;
        btn.innerHTML = originalHtml;
    }
}

// ============= UTILITY FUNCTIONS =============

function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.toString().replace(/[&<>"']/g, m => map[m]);
}
