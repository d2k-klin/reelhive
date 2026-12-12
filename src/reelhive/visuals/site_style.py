"""Measure a small visual vocabulary in the existing capture session. Never import CSS or web fonts."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, ValidationError

Hex = Annotated[str, Field(pattern=r"^#[0-9a-f]{6}$")]


class SiteStyle(BaseModel):
    background: Hex | None
    text: Hex | None
    accent: Hex | None
    typography: Literal["sans", "serif", "mono"]
    heading_weight: int = Field(ge=600, le=850)
    rounding: float | None = Field(ge=0, le=0.5)


STYLE_JS = r"""masks => {
  const visible = node => {
    if (masks.some(selector => node.closest(selector))) return false;
    const rect = node.getBoundingClientRect(), style = getComputedStyle(node);
    return rect.width && rect.height && style.visibility === 'visible' && Number(style.opacity) > 0;
  };
  const hex = css => {
    const parts = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(css);
    return parts ? '#' + parts.slice(1).map(v => Number(v).toString(16).padStart(2, '0')).join('') : null;
  };
  const heading = [...document.querySelectorAll('h1,h2')].find(visible);
  if (!heading && !document.body) return null;
  const title = getComputedStyle(heading || document.body);
  const family = title.fontFamily.toLowerCase();
  const typography = /mono|courier|consolas|menlo/.test(family) ? 'mono'
    : /\bserif\b|georgia|times new roman|garamond|lora|merriweather/.test(family.replaceAll('sans-serif',''))
    ? 'serif' : 'sans';
  const actions = [...document.querySelectorAll('button,[role=button],a[href],input[type=submit]')]
    .slice(0, 100).filter(visible);
  const canvas = hex(getComputedStyle(document.body).backgroundColor)
    || hex(getComputedStyle(document.documentElement).backgroundColor);
  const button = actions.find(el => {
    const bg = hex(getComputedStyle(el).backgroundColor);
    return bg && bg !== canvas && bg !== '#ffffff' && bg !== '#efefef';
  });
  const buttonStyle = button && getComputedStyle(button);
  return {
    typography, background: canvas, text: hex(title.color),
    accent: buttonStyle ? hex(buttonStyle.backgroundColor) : null,
    heading_weight: Math.min(850, Math.max(600, Math.round(Number(title.fontWeight) || 700))),
    rounding: button ? Math.min(0.5, (parseFloat(buttonStyle.borderTopLeftRadius) || 0)
      / Math.max(1, button.getBoundingClientRect().height)) : null,
  };
}"""


def measure(page, masks: list[str]) -> dict | None:
    try:
        return SiteStyle.model_validate(page.evaluate(STYLE_JS, masks)).model_dump()
    except ValidationError:
        return None
