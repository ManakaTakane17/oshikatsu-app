let globalAssets = [];

async function fetchGroups() {
    try {
        const response = await fetch('/api/groups');
        const groups = await response.json();
        const filterSelect = document.getElementById('groupFilter');
        
        filterSelect.innerHTML = '<option value="ALL">すべての界隈</option>';
        groups.forEach(group => {
            const option = document.createElement('option');
            option.value = group;
            option.textContent = group;
            filterSelect.appendChild(option);
        });
    } catch (error) {
        console.error('グループの取得に失敗しました:', error);
    }
}

async function fetchAssets() {
    try {
        const group = document.getElementById('groupFilter').value;
        const url = group === 'ALL' ? '/api/assets' : `/api/assets?group=${encodeURIComponent(group)}`;
        const response = await fetch(`${url}&_=${new Date().getTime()}`);
        globalAssets = await response.json();
        filterAssets();
    } catch (error) {
        console.error('データの取得に失敗しました:', error);
    }
}

function renderAssets(assets) {
    const grid = document.getElementById('assetGrid');
    grid.innerHTML = '';

    if (assets.length === 0) {
        grid.innerHTML = '<div class="col-span-1 md:col-span-2 text-center text-slate-400 py-12 bg-white rounded-2xl border border-slate-200">条件に一致する資産が見つかりません。</div>';
        return;
    }

    assets.forEach(asset => {
        const photoHtml = asset.photo_path 
            ? `<img src="${asset.photo_path}" alt="グッズ画像" class="w-full h-48 object-cover cursor-zoom-in hover:opacity-90 transition" onclick="openImageModal('${asset.photo_path}')">`
            : `<div class="w-full h-48 bg-slate-100 flex items-center justify-center text-slate-300 text-sm">画像なし</div>`;

        const card = document.createElement('div');
        card.className = 'bg-white rounded-2xl shadow-sm border border-slate-200 overflow-hidden hover:shadow-md transition';
        card.innerHTML = `
            ${photoHtml}
            <div class="p-4 relative">
                <div class="absolute top-0 right-0 transform translate-x-2 -translate-y-4">
                    <span class="bg-light text-primary text-[10px] font-bold px-2 py-1 rounded-full border border-primary">${asset.category}</span>
                </div>
                <h3 class="font-bold text-slate-800 mb-1 pr-16 line-clamp-2">${asset.item_name}</h3>
                <p class="text-xs text-secondary font-bold mb-1">✨ ${asset.group}</p>
                <p class="text-sm text-slate-500 font-bold mb-3 border-b pb-2">👤 ${asset.member_name}</p>
                <div class="space-y-1.5 text-xs text-slate-600">
                    <p class="flex items-center gap-2"><span class="w-4 text-center">📍</span> ${asset.location}</p>
                    <p class="flex items-center gap-2"><span class="w-4 text-center">✨</span> ${asset.status}</p>
                    <p class="flex items-center gap-2"><span class="w-4 text-center">🕒</span> 最終更新: <span class="text-slate-400">${asset.meta_data.updated_at || asset.meta_data.created_at}</span></p>
                </div>
                <div class="mt-4 flex justify-end">
                    <button onclick="editAsset('${asset.asset_id}')" class="text-xs bg-slate-50 hover:bg-slate-100 text-slate-600 px-3 py-1.5 rounded-lg border border-slate-200 transition font-bold">
                        ✏️ 編集
                    </button>
                </div>
            </div>
        `;
        grid.appendChild(card);
    });
}

function updateCount(count) {
    document.getElementById('assetCount').textContent = `${count} 件の資産`;
}

function filterAssets() {
    const keyword = document.getElementById('keywordSearch').value.toLowerCase();
    const category = document.getElementById('categoryFilter').value;

    const filtered = globalAssets.filter(asset => {
        const matchKeyword = asset.item_name.toLowerCase().includes(keyword) || 
                             asset.location.toLowerCase().includes(keyword) ||
                             asset.member_name.toLowerCase().includes(keyword);
        const matchCategory = category === 'ALL' || asset.category === category;
        return matchKeyword && matchCategory;
    });

    renderAssets(filtered);
    updateCount(filtered.length);
}

document.getElementById('keywordSearch').addEventListener('input', filterAssets);
document.getElementById('groupFilter').addEventListener('change', fetchAssets);
document.getElementById('categoryFilter').addEventListener('change', filterAssets);

document.getElementById('assetForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const formData = new FormData(e.target);
    const submitBtn = document.getElementById('submitBtn');
    const originalText = submitBtn.textContent;
    
    submitBtn.textContent = '登録中...';
    submitBtn.disabled = true;

    try {
        const response = await fetch('/api/assets', {
            method: 'POST',
            body: formData
        });
        
        if (response.ok) {
            e.target.reset();
            document.getElementById('fileNameDisplay').textContent = 'ファイルを選択してください';
            document.getElementById('editAssetId').value = '';
            document.getElementById('formTitle').textContent = '📋 資産新規登録';
            document.getElementById('cancelEditBtn').classList.add('hidden');
            submitBtn.textContent = '資産を台帳に反映（登録）';
            
            await fetchGroups();
            await fetchAssets();
        }
    } catch (error) {
        console.error('エラー:', error);
        alert('保存に失敗しました。');
    } finally {
        submitBtn.disabled = false;
        if(submitBtn.textContent === '登録中...') submitBtn.textContent = originalText;
    }
});

document.getElementById('photoInput').addEventListener('change', (e) => {
    const display = document.getElementById('fileNameDisplay');
    if (e.target.files.length > 0) {
        display.textContent = e.target.files[0].name;
    } else {
        display.textContent = 'ファイルを選択してください';
    }
});

window.editAsset = function(assetId) {
    const asset = globalAssets.find(a => a.asset_id === assetId);
    if (!asset) return;

    document.getElementById('editAssetId').value = asset.asset_id;
    document.getElementById('groupInput').value = asset.group;
    document.getElementById('memberInput').value = asset.member_name;
    document.getElementById('itemNameInput').value = asset.item_name;
    document.getElementById('categorySelect').value = asset.category;
    document.getElementById('statusSelect').value = asset.status;
    document.getElementById('locationInput').value = asset.location;
    
    document.getElementById('formTitle').textContent = `✏️ 資産編集: ${asset.asset_id}`;
    document.getElementById('submitBtn').textContent = '資産情報を更新';
    document.getElementById('cancelEditBtn').classList.remove('hidden');

    window.scrollTo({ top: 0, behavior: 'smooth' });
}

document.getElementById('cancelEditBtn').addEventListener('click', () => {
    document.getElementById('assetForm').reset();
    document.getElementById('editAssetId').value = '';
    document.getElementById('fileNameDisplay').textContent = 'ファイルを選択してください';
    document.getElementById('formTitle').textContent = '📋 資産新規登録';
    document.getElementById('submitBtn').textContent = '資産を台帳に反映（登録）';
    document.getElementById('cancelEditBtn').classList.add('hidden');
});

// 画像モーダル処理
const modal = document.getElementById('imageModal');
const modalImg = document.getElementById('modalImage');

window.openImageModal = function(src) {
    modalImg.src = src;
    modal.classList.remove('opacity-0', 'pointer-events-none');
}

modal.addEventListener('click', () => {
    modal.classList.add('opacity-0', 'pointer-events-none');
    setTimeout(() => { modalImg.src = ''; }, 300);
});

// 初期化
fetchGroups().then(fetchAssets);