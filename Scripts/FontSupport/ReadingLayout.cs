using System;
using System.Linq;
using TMPro;
using UnityEngine;

namespace BloodwoodDungeonChinese
{
    internal static class ReadingLayout
    {
        internal static void Install(TextMeshProUGUI[] labels, TextMeshProUGUI story)
        {
            Canvas.ForceUpdateCanvases();
            LocalizeMapHeadings(labels);
            foreach (var label in labels.Where(label => label.gameObject.scene.IsValid()))
            {
                var rect = label.rectTransform;
                var parent = rect.parent;
                if (parent == null) continue;
                if (parent.name == "Image" && HasAncestor(parent, "SideBar"))
                {
                    LayoutSidebarLabel(label, (RectTransform)parent);
                }
                else if (label.name == "Text (TMP)" && label.text.Any(IsHan)
                    && HasAncestor(parent, "MapsProper") && parent.GetComponent<UnityEngine.UI.Image>() != null)
                {
                    label.margin = new Vector4(2, 2, 2, 2);
                    label.lineSpacing = 12;
                    Fit(label, label.fontSize * 0.8f, TextWrappingModes.NoWrap);
                }
                else if (parent.name.StartsWith("OptionButton", StringComparison.Ordinal))
                {
                    rect.anchorMin = Vector2.zero;
                    rect.anchorMax = Vector2.one;
                    rect.offsetMin = new Vector2(8, 5);
                    rect.offsetMax = new Vector2(-8, -5);
                    label.margin = Vector4.zero;
                    label.verticalAlignment = VerticalAlignmentOptions.Middle;
                    label.lineSpacing = 24;
                    Fit(label, 14, TextWrappingModes.Normal);
                }
                else if (label.name == parent.name + "Text"
                    && (parent.name == "HP" || parent.name == "Strength"
                        || parent.name == "Fighting" || parent.name == "Armor"))
                {
                    SeparateHudColumns(label, parent.Find(parent.name + "Stat")?.GetComponent<TextMeshProUGUI>());
                }
                else if (parent.name == "VolumeSliders" && label.name.EndsWith("VolumeText", StringComparison.Ordinal))
                {
                    var slider = parent.Find(label.name.Substring(0, label.name.Length - 4) + "Slider") as RectTransform;
                    if (slider != null)
                    {
                        rect.anchoredPosition = new Vector2(rect.anchoredPosition.x, slider.anchoredPosition.y);
                        label.margin = Vector4.zero;
                        label.verticalAlignment = VerticalAlignmentOptions.Middle;
                        Fit(label, 14, TextWrappingModes.NoWrap);
                    }
                }
                else if (label.name == "PixelResolutionText")
                {
                    var first = parent.Find("800_450_Button") as RectTransform;
                    if (first == null) continue;
                    rect.sizeDelta = new Vector2(160, 28);
                    rect.anchoredPosition = new Vector2(rect.anchoredPosition.x, first.anchoredPosition.y + 33);
                    label.margin = Vector4.zero;
                    label.verticalAlignment = VerticalAlignmentOptions.Middle;
                    Fit(label, 14, TextWrappingModes.NoWrap);
                }
                else if (label.name == "StatsDetailed")
                {
                    LayoutStatColumns(label, FindText(parent, "StatsDetailedNumbers"), 7, 57, false);
                }
                else if (label.name == "Stats")
                {
                    if (parent.name == "Hero" || parent.name == "Enemy")
                        AlignArenaRows(label, parent, "FightingPowerStat", "TacticsStat", "LuckStat", "InTotalStat");
                    else if (parent.name == "StatsSection")
                        LayoutDamageRows(label, parent);
                    else if (parent.name == "HeroStats" || parent.name == "OpponentStats")
                        LayoutStatColumns(label, FindText(parent, "StatsNumbers"), 4, 35, parent.name == "OpponentStats");
                }
                else if (parent.name == "Texts" && label.name.EndsWith("Description", StringComparison.Ordinal))
                {
                    label.lineSpacing = 34;
                    Fit(label, 15, TextWrappingModes.Normal);
                }
                else if (label.name == "ItemText" && parent.name.StartsWith("Carried", StringComparison.Ordinal))
                {
                    Fit(label, label.fontSize * 0.65f, TextWrappingModes.NoWrap);
                }
                else if (label.text.Length <= 18 && label.text.Any(IsHan)
                    && label.text.IndexOfAny(new[] { '\r', '\n', '<' }) < 0
                    && label.margin.y == 0 && label.margin.w == 0)
                {
                    Fit(label, label.fontSize * 0.64f, TextWrappingModes.NoWrap);
                }
            }
            if (story != null)
            {
                var book = story.transform.parent.parent;
                var firstOption = book.Find("Options/Buttons/OptionButton1") as RectTransform;
                if (firstOption == null) return;
                var rect = story.rectTransform;
                float bottom = rect.InverseTransformPoint(
                    firstOption.TransformPoint(new Vector3(0, firstOption.rect.yMax, 0))).y + 14;
                var margin = story.margin;
                margin.y += 24;
                if (bottom >= rect.rect.yMax - margin.y) return;
                margin.w = bottom - rect.rect.yMin;
                story.margin = margin;
                story.verticalAlignment = VerticalAlignmentOptions.Top;
                story.lineSpacing = 42;
                story.paragraphSpacing = 0;
                Fit(story, 14, TextWrappingModes.Normal);
            }
        }

        private static void LocalizeMapHeadings(TextMeshProUGUI[] labels)
        {
            const string original = "BLOODWOOD";
            const string localized = "血木林";
            var headings = labels.Where(label => label.gameObject.scene.IsValid()
                && label.transform.parent != null
                && (label.transform.parent.name == "BLOODWOOD"
                    || label.transform.parent.name == "BLOODWOOD (1)"))
                .GroupBy(label => label.transform.parent);
            foreach (var heading in headings)
            {
                var letters = heading.OrderBy(label => label.transform.GetSiblingIndex()).ToArray();
                if (string.Concat(letters.Select(label => label.text)) != original)
                    continue;
                foreach (var letter in letters)
                    letter.text = "";
                for (int index = 0; index < localized.Length; index++)
                    letters[index * 3 + 1].text = localized[index].ToString();
            }
        }

        private static bool IsHan(char value) => value >= '\u3400' && value <= '\u9fff';

        private static bool HasAncestor(Transform item, string name)
        {
            for (; item != null; item = item.parent)
                if (item.name == name) return true;
            return false;
        }

        private static void LayoutSidebarLabel(TextMeshProUGUI label, RectTransform image)
        {
            var rect = label.rectTransform;
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
            rect.anchoredPosition = new Vector2(0, image.rect.yMin + 34);
            rect.sizeDelta = new Vector2(image.rect.width - 32, 44);
            label.margin = Vector4.zero;
            label.alignment = TextAlignmentOptions.Midline;
            label.fontSize = 26;
            Fit(label, 20, TextWrappingModes.NoWrap);
        }

        private static void Fit(TextMeshProUGUI label, float minimum, TextWrappingModes wrapping)
        {
            label.fontSizeMax = label.fontSize;
            label.fontSizeMin = Mathf.Min(label.fontSize, minimum);
            label.textWrappingMode = wrapping;
            label.lineSpacingAdjustment = 0;
            label.enableAutoSizing = true;
        }

        private static void SeparateHudColumns(TextMeshProUGUI label, TextMeshProUGUI value)
        {
            if (value == null) return;
            var rect = label.rectTransform;
            var valueRect = value.rectTransform;
            float left = rect.anchoredPosition.x + rect.rect.xMin + label.margin.x;
            float right = valueRect.anchoredPosition.x + valueRect.rect.xMax - value.margin.z;
            const float gap = 8;
            float valueWidth = label.name == "HPText" ? 78 : 48;
            float labelRight = right - valueWidth - gap;
            if (labelRight <= left) return;

            label.text = label.text.TrimEnd('\r', '\n');
            SetHudCell(label, left, labelRight, rect.anchoredPosition.y, TextAlignmentOptions.MidlineLeft);
            SetHudCell(value, right - valueWidth, right, rect.anchoredPosition.y, TextAlignmentOptions.MidlineRight);
        }

        private static void SetHudCell(TextMeshProUGUI label, float left, float right, float y,
            TextAlignmentOptions alignment)
        {
            var rect = label.rectTransform;
            rect.sizeDelta = new Vector2(right - left, rect.sizeDelta.y);
            rect.anchoredPosition = new Vector2((left + right) / 2, y);
            label.margin = Vector4.zero;
            label.alignment = alignment;
            Fit(label, 12, TextWrappingModes.NoWrap);
        }

        private static TextMeshProUGUI FindText(Transform parent, string name)
        {
            return parent.Find(name)?.GetComponent<TextMeshProUGUI>();
        }

        private static Vector3 PointIn(Transform frame, RectTransform rect, float x, float y)
        {
            return frame.InverseTransformPoint(rect.TransformPoint(new Vector3(x, y, 0)));
        }

        private static float LeftEdge(TextMeshProUGUI label, Transform frame)
        {
            return PointIn(frame, label.rectTransform, label.rectTransform.rect.xMin + label.margin.x, 0).x;
        }

        private static float RightEdge(TextMeshProUGUI label, Transform frame)
        {
            return PointIn(frame, label.rectTransform, label.rectTransform.rect.xMax - label.margin.z, 0).x;
        }

        private static float ValueCenter(TextMeshProUGUI value, Transform frame)
        {
            var rect = value.rectTransform;
            return PointIn(frame, rect, 0, rect.rect.center.y + (value.margin.w - value.margin.y) * 0.5f).y;
        }

        private static void LayoutStatColumns(TextMeshProUGUI labels, TextMeshProUGUI numbers, int count,
            float spacing, bool leadingBlank)
        {
            if (numbers == null) return;
            // The full inventory panel rotates both columns by 90 degrees
            // relative to their parent. Use the label's reading axes.
            var frame = labels.transform;
            float left = LeftEdge(labels, frame);
            float right = RightEdge(numbers, frame);
            var rect = numbers.rectTransform;
            float first = PointIn(frame, rect, 0, rect.rect.yMax - numbers.margin.y).y
                - numbers.fontSize * 0.6f - (leadingBlank ? spacing : 0);
            var rows = Enumerable.Range(0, count).Select(i => first - i * spacing).ToArray();
            float split = Mathf.Lerp(left, right, count == 7 ? 0.66f : 0.57f);
            BindRows(labels, frame, rows, left, split - 5, spacing - 5);
            BindRows(numbers, frame, rows, split + 5, right, spacing - 5, rightAligned: true);
        }

        private static void AlignArenaRows(TextMeshProUGUI labels, Transform frame, params string[] fields)
        {
            var values = fields.Select(field => FindText(frame, field)).ToArray();
            if (values.Any(value => value == null)) return;
            var rows = values.Select(value => ValueCenter(value, frame)).ToArray();
            float left = LeftEdge(labels, frame);
            float split = values.Min(value => LeftEdge(value, frame));
            BindRows(labels, frame, rows, left, split - 10, 42);
            for (int i = 0; i < values.Length; i++)
                BindRows(values[i], frame, new[] { rows[i] }, split, RightEdge(values[i], frame), 42,
                    rightAligned: true);

            var bar = FindText(frame, "Bar");
            if (bar != null && rows.Length == 4)
            {
                // Allow the roll to keep every dot inside the space before the dice.
                float middle = (rows[2] + rows[3]) * 0.5f;
                BindRows(bar, frame, new[] { middle }, LeftEdge(bar, frame),
                    RightEdge(values[0], frame) + 240, 34);
            }
        }

        private static void LayoutDamageRows(TextMeshProUGUI labels, Transform frame)
        {
            bool heroHit = frame.parent.name == "Arena2HeroIsHit";
            AlignArenaRows(labels, frame, heroHit ? "EnemyStrengthStat" : "HeroStrengthStat",
                heroHit ? "EnemyLuckStat" : "HeroLuckStat", heroHit ? "HeroArmorStat" : "EnemyArmorStat");
            var total = FindText(frame, "TotalDamageText");
            var result = FindText(frame, heroHit ? "TotalDamageToHeroStat" : "TotalDamageToEnemyStat");
            if (total == null || result == null) return;
            float left = LeftEdge(labels, frame);
            float right = RightEdge(result, frame);
            float center = ValueCenter(total, frame);
            BindRows(total, frame, new[] { center }, left, right, 42);
            BindRows(result, frame, new[] { ValueCenter(result, frame) }, left, right, 42);
        }

        // The game's numeric fields are populated throughout the dice and save
        // flows. Apply the same cells whenever TMP regenerates their glyphs.
        private static void BindRows(TextMeshProUGUI label, Transform frame, float[] centers, float left,
            float right, float height, bool rightAligned = false)
        {
            if (right <= left) return;
            label.enableAutoSizing = false;
            label.textWrappingMode = TextWrappingModes.NoWrap;
            label.overflowMode = TextOverflowModes.Overflow;
            label.OnPreRenderText += info =>
            {
                int row = 0;
                for (int lineIndex = 0; lineIndex < info.lineCount && row < centers.Length; lineIndex++)
                {
                    var line = info.lineInfo[lineIndex];
                    var low = new Vector2(float.PositiveInfinity, float.PositiveInfinity);
                    var high = new Vector2(float.NegativeInfinity, float.NegativeInfinity);
                    for (int i = line.firstCharacterIndex; i <= line.lastCharacterIndex; i++)
                    {
                        var character = info.characterInfo[i];
                        if (!character.isVisible) continue;
                        low = Vector2.Min(low, PointIn(frame, label.rectTransform, character.bottomLeft.x, character.bottomLeft.y));
                        high = Vector2.Max(high, PointIn(frame, label.rectTransform, character.topRight.x, character.topRight.y));
                    }
                    if (float.IsInfinity(low.x)) continue;
                    float scale = Mathf.Min(1, (right - left) / (high.x - low.x), height / (high.y - low.y));
                    float anchor = rightAligned ? high.x : low.x;
                    float x = rightAligned ? right : left;
                    float y = centers[row++];
                    for (int i = line.firstCharacterIndex; i <= line.lastCharacterIndex; i++)
                    {
                        var character = info.characterInfo[i];
                        if (!character.isVisible) continue;
                        var vertices = info.meshInfo[character.materialReferenceIndex].vertices;
                        for (int corner = 0; corner < 4; corner++)
                        {
                            int index = character.vertexIndex + corner;
                            Vector3 point = frame.InverseTransformPoint(label.transform.TransformPoint(vertices[index]));
                            point.x = x + (point.x - anchor) * scale;
                            point.y = y + (point.y - (low.y + high.y) * 0.5f) * scale;
                            vertices[index] = label.transform.InverseTransformPoint(frame.TransformPoint(point));
                        }
                    }
                }
            };
            label.SetVerticesDirty();
        }
    }
}
