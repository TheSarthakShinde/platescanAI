const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const previewImg = document.getElementById('previewImg');
const uploadPlaceholder = document.getElementById('uploadPlaceholder');
const scanline = document.getElementById('scanline');
const triggerUploadBtn = document.getElementById('triggerUploadBtn');
const retakeBtn = document.getElementById('retakeBtn');

// Click zones to open file explorer
dropZone.addEventListener('click', () => fileInput.click());
triggerUploadBtn.addEventListener('click', () => fileInput.click());
retakeBtn.addEventListener('click', () => fileInput.click());

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) handleImageUpload(file);
});

async function handleImageUpload(file) {
    // Show preview and scanning animation
    const reader = new FileReader();
    reader.onload = (e) => {
        previewImg.src = e.target.result;
        previewImg.hidden = false;
        uploadPlaceholder.hidden = true;
        scanline.hidden = false;
    };
    reader.readAsDataURL(file);

    const formData = new FormData();
    formData.append('food_image', file);

    try {
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Analysis failed');

        // Populate Dashboard UI Elements
        document.getElementById('foodName').textContent = data.food_name;
        document.getElementById('foodPortion').textContent = `Estimated portion: ${data.portion_size}`;
        document.getElementById('caloriesNum').textContent = data.calories;
        
        document.getElementById('qProtein').textContent = `${data.protein_grams}g`;
        document.getElementById('qCarbs').textContent = `${data.carbs_grams}g`;
        document.getElementById('qFats').textContent = `${data.fats_grams}g`;

        document.getElementById('healthStatus').textContent = data.health_status;
        document.getElementById('healthScoreNum').textContent = data.health_score;

        // Breakdown column mapping
        document.getElementById('bProtein').textContent = `${data.protein_grams}g`;
        document.getElementById('bCarbs').textContent = `${data.carbs_grams}g`;
        document.getElementById('bFats').textContent = `${data.fats_grams}g`;
        document.getElementById('bFiber').textContent = `${data.fiber_grams}g`;
        document.getElementById('bSugar').textContent = `${data.sugar_grams}g`;
        document.getElementById('bSodium').textContent = `${data.sodium_mg}mg`;

        // Render Detected Items Tags
        const detectedContainer = document.getElementById('detectedItemsContainer');
        detectedContainer.innerHTML = '';
        data.detected_items.forEach(item => {
            const span = document.createElement('span');
            span.className = 'tag-item';
            span.textContent = item;
            detectedContainer.appendChild(span);
        });

        // Render Health Tags
        const tagsContainer = document.getElementById('healthTagsContainer');
        tagsContainer.innerHTML = '';
        data.health_tags.forEach(tag => {
            const chip = document.createElement('span');
            chip.className = 'chip';
            chip.textContent = tag;
            tagsContainer.appendChild(chip);
        });

        // Tip text
        document.getElementById('tipText').textContent = data.tip;

    } catch (err) {
        alert("Error analyzing image: " + err.message);
    } finally {
        scanline.hidden = true;
    }
}