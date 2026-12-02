// Muestra una vista previa de la foto elegida (camara del celular o archivo de la PC)
document.querySelectorAll('input[type="file"][data-preview]').forEach((input) => {
    const img = document.getElementById(input.dataset.preview);
    input.addEventListener("change", () => {
        const f = input.files[0];
        if (!f) { img.style.display = "none"; return; }
        img.src = URL.createObjectURL(f);
        img.style.display = "block";
    });
});
