let chart = null;

function renderChart(forecast) {
    const labels = forecast.map(f => f.date);
    const temps = forecast.map(f => f.temp);

    if (chart) chart.destroy(); // Clear previous chart

    chart = new Chart(document.getElementById('forecastChart'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Temperature (°C)',
                data: temps,
                borderColor: 'orange',
                fill: true,
                tension: 0.3,
                backgroundColor: 'rgba(255, 165, 0, 0.2)',
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: { beginAtZero: false }
            }
        }
    });
}

function displayWeather(data) {
    document.getElementById('weatherCard').classList.remove('d-none');
    document.getElementById('cityName').innerText = data.weather.city;
    document.getElementById('icon').src = `http://openweathermap.org/img/wn/${data.weather.icon}@2x.png`;
    document.getElementById('desc').innerText = data.weather.description;
    document.getElementById('temp').innerText = data.weather.temperature;
    document.getElementById('humidity').innerText = data.weather.humidity;
    renderChart(data.forecast);
}

function getCityWeather() {
    const city = document.getElementById('cityInput').value;
    fetch('/weather', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ city: city })
    })
    .then(res => res.json())
    .then(displayWeather)
    .catch(() => alert("City not found!"));
}

function getLocationWeather() {
    navigator.geolocation.getCurrentPosition(pos => {
        const { latitude, longitude } = pos.coords;
        fetch('/weather', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lat: latitude, lon: longitude })
        })
        .then(res => res.json())
        .then(displayWeather)
        .catch(() => alert("Failed to get weather."));
    }, () => alert("Location permission denied."));
}
