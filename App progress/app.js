console.log("App loaded");

const countryInput = document.getElementById("country-input");
const searchButton = document.getElementById("search-button");
const resultsList = document.getElementById("results-list");
const countryName = document.getElementById("country-name");

async function loadCountry() {
  const input = document.getElementById('country-input');
  const country = input.value;
  const url = `https://countries.dev/name/${country}`;

  const response = await fetch(url);
  const data = await response.json();

  const countryData = data[0];

  console.log("countryData:", countryData);
  console.log("capital field:", countryData.capital);
  console.log("region field:", countryData.region);

  const nameEl = document.getElementById('country-name');
  const capitalEl = document.getElementById('country-capital');
  const regionEl = document.getElementById('country-region');

  nameEl.textContent = countryData.name.common;
  capitalEl.textContent = countryData.capital;
  regionEl.textContent = countryData.region;
}
  // clear old results
  resultsList.innerHTML = "";

searchButton.addEventListener("click", function () {
  loadCountry();
});

const countryData = {
    "name": "coountryData.name.common",
    "capital": "countryData.capital[0]",
    'region': "countryData.region",
  };