
document.addEventListener("DOMContentLoaded", function () {

  // Mobile navigation
  const menuToggle = document.querySelector(".menu-toggle");
  const navigation = document.querySelector(".primary-nav");

  if (menuToggle && navigation) {
    menuToggle.addEventListener("click", function () {
      const isOpen = menuToggle.getAttribute("aria-expanded") === "true";
      menuToggle.setAttribute("aria-expanded", String(!isOpen));
      navigation.classList.toggle("nav-open", !isOpen);
    });

    navigation.addEventListener("click", function (event) {
      if (event.target.closest("a")) {
        menuToggle.setAttribute("aria-expanded", "false");
        navigation.classList.remove("nav-open");
      }
    });
  }

  // Detection elements
  const imageInput = document.getElementById("leaf-image");
  const dropZone = document.getElementById("drop-zone");
  const preview = document.getElementById("image-preview");
  const placeholder = document.getElementById("upload-placeholder");
  const changeImage = document.getElementById("change-image");
  const imageError = document.getElementById("image-error");

  const analyzeButton = document.getElementById("analyze-button");
  const cropSelect = document.getElementById("crop-select");
  const analysisMessage = document.getElementById("analysis-message");

  const resultPanel = document.getElementById("result-panel");
  const resultDisease = document.getElementById("result-disease");
  const resultCrop = document.getElementById("result-crop");
  const resultStatus = document.getElementById("result-status");
  const resultConfidence = document.getElementById("result-confidence");
  const resultWarning = document.getElementById("result-warning");

  let previewUrl = null;

  const allowedTypes = [
    "image/jpeg",
    "image/png",
    "image/webp"
  ];

  function showToast(message) {
    const toast = document.getElementById("toast");

    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("toast-visible");

    window.setTimeout(function () {
      toast.classList.remove("toast-visible");
    }, 4000);
  }

  // Safely create advisory content
  function createAdvisoryList(title, items, className) {

    const card = document.createElement("article");
    card.className = "panel advice-card " + className;

    const heading = document.createElement("h3");
    heading.textContent = title;

    const list = document.createElement("ul");

    items.forEach(function (item) {
      const listItem = document.createElement("li");
      listItem.textContent = item;
      list.appendChild(listItem);
    });

    card.appendChild(heading);
    card.appendChild(list);

    return card;
  }

  // Display AI advisory
  function displayAdvisory(advisory) {

    const advisoryContainer =
      document.getElementById("result-advisory");

    if (!advisoryContainer) return;

    advisoryContainer.replaceChildren();

    const heading = document.createElement("h2");
    heading.textContent = "Crop Health Advisory";

    advisoryContainer.appendChild(heading);

    if (!advisory || advisory.message) {

      const message = document.createElement("p");

      message.textContent = advisory
        ? advisory.message
        : "No advisory information available.";

      advisoryContainer.appendChild(message);
      return;
    }

    const advisoryGrid = document.createElement("div");
    advisoryGrid.className = "advisory-grid";

    advisoryGrid.appendChild(
      createAdvisoryList(
        "Symptoms",
        advisory.symptoms || [],
        "symptom-card"
      )
    );

    advisoryGrid.appendChild(
      createAdvisoryList(
        "Treatment Guidance",
        advisory.treatment || [],
        "treatment-card"
      )
    );

    advisoryGrid.appendChild(
      createAdvisoryList(
        "Prevention",
        advisory.prevention || [],
        "prevention-card"
      )
    );

    advisoryContainer.appendChild(advisoryGrid);

    const disclaimer = document.createElement("p");
    disclaimer.className = "advisory-disclaimer";
    disclaimer.textContent =
      "This is general educational guidance, not a confirmed diagnosis or pesticide prescription. Consult a local agricultural expert before treatment.";

    advisoryContainer.appendChild(disclaimer);
  }

  // Image preview
  function showImage(file) {

    if (!file) return;

    if (!allowedTypes.includes(file.type)) {
      imageError.textContent = "Only JPG, PNG and WEBP images are allowed.";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      imageError.textContent = "Image size must not exceed 5 MB.";
      return;
    }

    imageError.textContent = "";

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    previewUrl = URL.createObjectURL(file);

    preview.src = previewUrl;
    preview.hidden = false;

    placeholder.hidden = true;
    changeImage.hidden = false;

    if (resultPanel) {
      resultPanel.hidden = true;
    }

    if (analysisMessage) {
      analysisMessage.textContent =
        "Image selected. Choose your crop and analyze it.";
    }
  }

  if (imageInput && dropZone) {

    imageInput.addEventListener("change", function () {
      showImage(imageInput.files[0]);
    });

    dropZone.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        imageInput.click();
      }
    });

    ["dragenter", "dragover"].forEach(function (eventName) {
      dropZone.addEventListener(eventName, function (event) {
        event.preventDefault();
        dropZone.classList.add("drag-over");
      });
    });

    ["dragleave", "drop"].forEach(function (eventName) {
      dropZone.addEventListener(eventName, function (event) {
        event.preventDefault();
        dropZone.classList.remove("drag-over");
      });
    });

    dropZone.addEventListener("drop", function (event) {

      const file = event.dataTransfer.files[0];

      if (!file) return;

      const dataTransfer = new DataTransfer();
      dataTransfer.items.add(file);
      imageInput.files = dataTransfer.files;

      showImage(file);
    });
  }

  // Actual AI prediction
  if (analyzeButton && imageInput && cropSelect) {

    analyzeButton.addEventListener("click", async function () {

      const file = imageInput.files[0];
      const crop = cropSelect.value;

      imageError.textContent = "";

      if (!file) {
        imageError.textContent = "Choose a leaf image before continuing.";
        return;
      }

      if (!crop) {
        cropSelect.focus();
        showToast("Please select a crop.");
        return;
      }

      if (!allowedTypes.includes(file.type)) {
        imageError.textContent = "Please choose a JPG, PNG or WEBP image.";
        return;
      }

      if (file.size > 5 * 1024 * 1024) {
        imageError.textContent = "Image size must not exceed 5 MB.";
        return;
      }

      const formData = new FormData();

      formData.append("image", file);
      formData.append("crop", crop);

      analyzeButton.disabled = true;
      analyzeButton.textContent = "Analyzing image...";

      if (resultPanel) {
        resultPanel.hidden = true;
      }

      if (analysisMessage) {
        analysisMessage.textContent =
          "AI model is analyzing your leaf image. Please wait...";
      }

      try {

        const response = await fetch("/predict", {
          method: "POST",
          body: formData
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
          throw new Error(data.error || "Image analysis failed.");
        }

        const result = data.result;

        // Display prediction
        resultDisease.textContent = result.disease;
        resultCrop.textContent = "Crop: " + result.crop;
        resultStatus.textContent = result.status;
        resultConfidence.textContent = result.confidence + "%";
        resultWarning.textContent = result.warning;

        // Display disease advisory
        displayAdvisory(result.advisory);

        resultPanel.hidden = false;

        if (analysisMessage) {
          analysisMessage.textContent =
            "Image analysis completed successfully.";
        }

        resultPanel.scrollIntoView({
          behavior: "smooth",
          block: "nearest"
        });

      } catch (error) {

        if (analysisMessage) {
          analysisMessage.textContent =
            "Analysis could not be completed.";
        }

        showToast(error.message);

      } finally {

        analyzeButton.disabled = false;
        analyzeButton.innerHTML =
          'Analyze image <span>↗</span>';

      }

    });
  }

  // Report image filename
  const reportImage = document.getElementById("report-image");
  const reportFileName = document.getElementById("report-file-name");

  if (reportImage && reportFileName) {

    reportImage.addEventListener("change", function () {
      reportFileName.textContent = reportImage.files.length
        ? reportImage.files[0].name
        : "Choose an image from your device";
    });

  }

  // Report form
  const reportForm = document.getElementById("report-form");
  const reportFeedback = document.getElementById("report-feedback");

  if (reportForm && reportFeedback) {

    reportForm.addEventListener("submit", function (event) {

      event.preventDefault();

      if (!reportForm.reportValidity()) return;

      reportFeedback.textContent =
        "Form preview complete. This demo does not submit or save reports.";

      reportFeedback.classList.add("feedback-visible");

    });

  }

});
