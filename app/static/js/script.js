// app/static/js/script.js
document.addEventListener('DOMContentLoaded', function() {
    console.log("TerraGuard AI-Q UI Initialized.");

    // Smooth scroll for anchor links, if any are added later
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const targetElement = document.querySelector(this.getAttribute('href'));
            if(targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });

    // Could add interactive filters for the earthquake table later
    // Example: Filter table rows based on input
    // const searchInput = document.getElementById('earthquake-search');
    // if(searchInput) {
    //     searchInput.addEventListener('keyup', function() {
    //         const filter = searchInput.value.toLowerCase();
    //         const rows = document.querySelectorAll('.event-table tbody tr');
    //         rows.forEach(row => {
    //             const text = row.textContent.toLowerCase();
    //             row.style.display = text.includes(filter) ? '' : 'none';
    //         });
    //     });
    // }
});