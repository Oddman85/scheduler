console.log("JS file is loaded!");

const form = document.getElementById("task-form");
console.log("form is:", form);

// hook up the submit handler
form.addEventListener("submit", handleSubmit);

function handleSubmit(event) {
  event.preventDefault();

  const taskInput = document.getElementById("task-input");
  const newTask = taskInput.value;

  // 1) Create a new <li>
  const li = document.createElement("li");

  // 2) Put the text inside it
  li.textContent = newTask;

  // 3) When you click this <li>, toggle the "done" class
  li.addEventListener("click", function () {
    li.classList.toggle("done");
  });

  // 4) Attach it to the <ul>
  const taskList = document.getElementById("task-list");
  taskList.appendChild(li);

  // 5) Clear the input
  taskInput.value = "";

  const deleteButton = document.createElement("button");
  deleteButton.textContent = "x";

  deleteButton.addEventListener("click", function () {
    li.remove();
  });

  li.appendChild(deleteButton);
}

const clearAllButton = document.querySelector('#clear-all');

clearAllButton.addEventListener('click', function () {
  const taskList = document.getElementById('task-list');
  taskList.innerHTML = '';
});

const title = document.getElementById("main-title");
const button = document.getElementById("magic-button");

function handleButtonclick() {
  title.textContent = "Button was clicked!";
  title.style.color = "green";
};

button.addEventListener("click", handleButtonclick);

const nameInput = document.getElementById("name-input");
const greeting = document.getElementById("greeting");

async function getUsers() {
  console.log("1. Before fetch");

  const response = await fetch("https://jsonplaceholder.typicode.com/users");
  console.log("2. After fetch, response is:", response);

  const data = await response.json();
  console.log("3. After response.json(), data is:", data);

  // ---- New part: render to the page ----
  const list = document.createElement("ul");

  for (const user of data) {
    const li = document.createElement("li");
    li.textContent = user.name;   // use the title field
    list.appendChild(li);
  }
    console.log(data[0]);
    console.log(data[0].name)
  

  document.body.appendChild(list);
}

getUsers();