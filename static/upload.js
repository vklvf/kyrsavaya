const form = document.querySelector("form");
const input = form.querySelector("input");
const bar = form.querySelector("progress");
const statusText = form.querySelector("output");
const button = form.querySelector("button");
const extensions = input.accept.split(",");
const limit = Number(form.dataset.limit);

function message(text, error = false) {
  statusText.textContent = text;
  statusText.classList.toggle("error", error);
}

function problem(file) {
  if (!file) return "Выберите файл.";
  if (!file.size) return "Файл пуст.";
  if (file.size > limit) return "Размер файла превышает 10 МиБ.";
  if (!extensions.some(ext => file.name.toLowerCase().endsWith(ext)))
    return "Разрешены только PDF, PNG и JPEG.";
  return "";
}

input.onchange = () => {
  const file = input.files[0];
  bar.value = 0;
  document.querySelector("#name").textContent = file ? file.name + " · " + file.size.toLocaleString("ru-RU") + " байт" : "";
  const error = problem(file);
  message(error || "Готов к отправке", Boolean(error));
};

form.onsubmit = event => {
  event.preventDefault();
  if (button.disabled) return;
  const file = input.files[0];
  const error = problem(file);
  if (error) return message(error, true);
  const data = new FormData();
  data.append("file", file);
  const xhr = new XMLHttpRequest();
  xhr.open("POST", "/api/uploads");
  xhr.responseType = "json";
  input.disabled = button.disabled = true;
  bar.value = 0;
  message("Начинаем передачу");
  xhr.upload.onprogress = e => {
    if (!e.lengthComputable) {
      bar.removeAttribute("value");
      return message("Идёт передача");
    }
    bar.value = Math.floor(100 * e.loaded / e.total);
    message("Передано " + bar.value + " %");
  };
  xhr.upload.onload = () => { bar.value = 100; message("Ожидаем ответ сервера"); };
  xhr.onload = () => {
    const ok = xhr.status === 201 && Boolean(xhr.response?.id);
    message(ok ? "Файл сохранён" : xhr.response?.error || "Сервер отклонил запрос.", !ok);
  };
  xhr.onerror = xhr.onabort = () => message("Нет подтверждения сервера. Проверьте соединение.", true);
  xhr.onloadend = () => { input.disabled = button.disabled = false; };
  xhr.send(data);
};
