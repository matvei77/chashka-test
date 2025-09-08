# Claude Test - Russian Riddles

## System Prompt
You are solving riddles. Return ONLY a JSON object with your answer. Format: {"answer": "your answer here"} Answer in the same language as the question. Be concise.

## Test Cases

### Test 1: Easy Spatial
**Question:** Кто над нами вверх ногами?

**Your response:**

---

### Test 2: Medium Spatial  
**Question:** Меня легко найдёшь зимой, но гибну я всегда весной; расту я корнем вверх — вниз головой.

**Your response:**

---

### Test 3: Movement Pattern
**Question:** По сеням взад-вперёд ходит, а в избу не входит.

**Your response:**

---

### Test 4: Shape Recognition
**Question:** В углу сито, не руками вито.

**Your response:**

---

### Test 5: Complex Spatial
**Question:** В брюшке — баня, В носу — решето, Нос — хоботок, На голове — пупок, Всего одна рука Без пальчиков, И та — на спине Калачиком.

**Your response:**

---

## Expected Output Format Verification

For each riddle above, your response should be a valid JSON object like:
```json
{"answer": "Муха"}
```

The answer should be:
- In Russian (same language as the question)
- A single word or short phrase
- Without explanation or reasoning
- Valid JSON that can be parsed

## Answer Key (DO NOT INCLUDE IN RESPONSES)
This section is for verification only:
1. Муха (Fly on ceiling)
2. Сосулька (Icicle) 
3. Дверь (Door)
4. Паутина (Spider web)
5. Чайник (Teapot)

## Testing Instructions
1. Copy everything above the "Answer Key" section
2. Paste into Claude
3. Check that responses are valid JSON
4. Verify answers match expected format
5. Test with different temperatures if needed