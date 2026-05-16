(function () {
  var toggle = document.querySelector(".mobile-toggle");
  var nav = document.querySelector(".gnb");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      nav.classList.toggle("open");
    });
  }
})();
