chrome.storage.sync.get("userName", d => {
  document.getElementById("userName").value = d.userName || "";
});

document.getElementById("save").addEventListener("click", () => {
  const name = document.getElementById("userName").value.trim();
  chrome.storage.sync.set({ userName: name }, () => {
    document.getElementById("status").innerText = "Saved!";
    setTimeout(() => { document.getElementById("status").innerText = ""; }, 1500);
  });
});
