// All words of the interface. A language is one file in lang/ and one line here.
import de from "./lang/de.json" with { type: "json" };
import en from "./lang/en.json" with { type: "json" };

export const LANGUAGES = { de, en };
const known = new Map();

const make = (lang) => {
  const texts = LANGUAGES[lang];
  const plural = new Intl.PluralRules(lang);
  const number = new Intl.NumberFormat(lang, { maximumFractionDigits: 1 });
  const percent = new Intl.NumberFormat(lang, { style: "percent" });
  const soft = texts.soft_hyphens.split(" ").filter(Boolean).map((x) => [x.replace("-", ""), x.replace("-", "\u00ad")]);

  const t = (key, values = {}) => {
    const form = values.count === undefined ? "other" : plural.select(values.count);
    const text = texts[key] ?? texts[`${key}_${form}`] ?? texts[`${key}_other`] ?? en[key] ?? key;
    return text.replace(/\{(\w+)\}/g, (all, name) => {
      const value = values[name];
      return value === undefined ? all : typeof value === "number" ? number.format(value) : value;
    });
  };
  t.lang = lang;
  t.percent = (value) => percent.format(value / 100);
  // Groups and scenes of the gallery carry their own names.
  t.title = (item) => item[lang] ?? item.en;
  // Break long names where a syllable ends.
  t.breakable = (name) => soft.reduce((a, [word, split]) => a.replace(word, split), name);
  return t;
};

// Words in a language such as "de" or "de-AT", English if it is not there.
export const translator = (language) => {
  const lang = [language, language?.split(/[-_]/)[0]].find((x) => Object.hasOwn(LANGUAGES, x ?? "")) ?? "en";
  if (!known.has(lang)) known.set(lang, make(lang));
  return known.get(lang);
};

// Where Home Assistant gives no user, its page still says the language.
export const pageTranslator = () => translator(document.documentElement.lang || navigator.language);
