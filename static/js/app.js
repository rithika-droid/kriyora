(function () {
  const DEFAULT_LANGUAGE = "en";
  const voiceButton = document.getElementById("voice-help-button");
  const languageSelector = document.getElementById("global-language-selector");
  const translationCache = new Map();
  const languageVoices = {
    en: ["en-IN", "en-GB", "en-US"],
    hi: ["hi-IN", "en-IN"],
    te: ["te-IN", "en-IN"],
    ta: ["ta-IN", "en-IN"],
    kn: ["kn-IN", "en-IN"],
    ml: ["ml-IN", "en-IN"],
    bn: ["bn-IN", "en-IN"],
    mr: ["mr-IN", "hi-IN", "en-IN"],
    gu: ["gu-IN", "hi-IN", "en-IN"],
    pa: ["pa-IN", "hi-IN", "en-IN"],
    ur: ["ur-IN", "ur-PK", "hi-IN", "en-IN"],
    or: ["or-IN", "hi-IN", "en-IN"],
    as: ["as-IN", "hi-IN", "en-IN"]
  };

  function getSelectedLanguage() {
    return localStorage.getItem("kriyora_language") || DEFAULT_LANGUAGE;
  }

  function setSelectedLanguage(language) {
    localStorage.setItem("kriyora_language", language);
    document.documentElement.lang = language;
    document.querySelectorAll(".language-input").forEach((input) => {
      input.value = language;
    });
  }

  function getEnglishBundle() {
    return window.KRIYORA_TRANSLATIONS.en || {};
  }

  function getUIString(key) {
    const bundle = getEnglishBundle();
    return bundle[key] || key;
  }

  async function translateText(text, targetLanguage) {
    if (!text || targetLanguage === DEFAULT_LANGUAGE) {
      return text;
    }

    const cacheKey = `${targetLanguage}:${text}`;
    if (translationCache.has(cacheKey)) {
      return translationCache.get(cacheKey);
    }

    try {
      const response = await fetch("/api/translate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, target_language: targetLanguage })
      });
      const data = await response.json();
      const translated = data.translated_text || text;
      translationCache.set(cacheKey, translated);
      return translated;
    } catch (error) {
      return text;
    }
  }

  async function applyTextTranslations(language) {
    const elements = Array.from(document.querySelectorAll("[data-i18n]"));
    for (const element of elements) {
      const key = element.dataset.i18n;
      const englishText = getUIString(key);
      const translated = await translateText(englishText, language);
      element.textContent = translated;
    }
  }

  async function applyPlaceholderTranslations(language) {
    const elements = Array.from(document.querySelectorAll("[data-i18n-placeholder]"));
    for (const element of elements) {
      const key = element.dataset.i18nPlaceholder;
      const englishText = getUIString(key);
      element.placeholder = await translateText(englishText, language);
    }
  }

  async function translateJobDescriptions(language) {
    const targets = Array.from(document.querySelectorAll(".translatable-job-text"));
    for (const node of targets) {
      const originalText = node.dataset.originalText || node.textContent;
      node.textContent = await translateText(originalText, language);
    }
  }

  function findClosestVoice(language) {
    const voices = window.speechSynthesis ? window.speechSynthesis.getVoices() : [];
    const preferredCodes = languageVoices[language] || languageVoices[DEFAULT_LANGUAGE];

    for (const code of preferredCodes) {
      const matched = voices.find((voice) => voice.lang.toLowerCase() === code.toLowerCase());
      if (matched) {
        return matched;
      }
    }

    for (const code of preferredCodes) {
      const matched = voices.find((voice) => voice.lang.toLowerCase().startsWith(code.slice(0, 2).toLowerCase()));
      if (matched) {
        return matched;
      }
    }

    return voices.find((voice) => voice.lang.toLowerCase().startsWith("en")) || null;
  }

  async function speakPageGuidance() {
    if (!("speechSynthesis" in window)) {
      return;
    }

    const language = getSelectedLanguage();
    const voiceKey = document.body.dataset.voiceKey;
    const englishMessage = getUIString(voiceKey);
    if (!englishMessage || englishMessage === voiceKey) {
      return;
    }

    const voice = findClosestVoice(language);
    const spokenText = await translateText(englishMessage, language);

    const utterance = new SpeechSynthesisUtterance(spokenText || englishMessage);
    if (voice) {
      utterance.voice = voice;
      utterance.lang = voice.lang;
    } else {
      utterance.lang = "en-IN";
    }

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }

  async function applyTranslations() {
    const language = getSelectedLanguage();
    if (languageSelector) {
      languageSelector.value = language;
    }
    await applyTextTranslations(language);
    await applyPlaceholderTranslations(language);
    await translateJobDescriptions(language);
    setSelectedLanguage(language);
  }

  if (languageSelector) {
    languageSelector.addEventListener("change", async (event) => {
      setSelectedLanguage(event.target.value);
      await applyTranslations();
      await speakPageGuidance();
    });
  }

  if (voiceButton) {
    voiceButton.addEventListener("click", () => {
      speakPageGuidance();
    });
  }

  if ("speechSynthesis" in window) {
    window.speechSynthesis.onvoiceschanged = () => {};
  }

  window.KRIYORA_APP = {
    getSelectedLanguage,
    getUIString,
    translateText
  };

  applyTranslations().then(() => {
    speakPageGuidance();
  });
})();
