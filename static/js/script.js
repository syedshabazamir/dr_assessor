
// Mobile sidebar
function toggleSidebar() {
    document.getElementById("sidebar").classList.toggle("show");
}

// Password visibility
function togglePassword(id) {
    const field = document.getElementById(id);

    if (!field) return;

    field.type = field.type === "password" ? "text" : "password";
}

// Notifications
function showToast(message) {
    const toast = document.getElementById("toast");

    toast.textContent = message;
    toast.classList.add("show");

    setTimeout(() => {
        toast.classList.remove("show");
    }, 2500);
}

// Placeholder navigation for features not implemented yet
function showComingSoon(event, feature) {
    event.preventDefault();
    showToast(feature + " module will be available in the next phase!");
}

// Dashboard chart
document.addEventListener("DOMContentLoaded", function () {

    const chartElement = document.getElementById("readinessChart");

    if (chartElement) {
        new Chart(chartElement, {
            type: "doughnut",

            data: {
                labels: [
                    "Good",
                    "Moderate",
                    "Needs Improvement",
                    "Critical"
                ],

                datasets: [{
                    data: window.readinessData || [0, 0, 0, 0],

                    backgroundColor: [
                        "#22c55e",
                        "#eab308",
                        "#f97316",
                        "#ef4444"
                    ],

                    borderWidth: 0,
                    hoverOffset: 10
                }]
            },

            options: {
                responsive: true,
                maintainAspectRatio: false,

                plugins: {
                    legend: {
                        position: "bottom"
                    }
                },

                cutout: "70%"
            }
        });
    }
});
