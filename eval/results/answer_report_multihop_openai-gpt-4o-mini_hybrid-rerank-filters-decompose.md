# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters+decompose`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 15:48.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 45.5% | 0.0% | 54.5% | 0.0% | 45.5% | 9.1% |

## Answers that were not correct

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3-7.6 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people) vs Wipro about ₹5.45-5.48 lakh (₹131,974 million attributable to shareholders, or ₹132,655 million profit for the period, / 242,156 employees). Any of these bases is acceptable; figures within about 2% are acceptable.` | answer: For the year ended March 31, 2026, Wipro reported a net income of ₹132,655 million and had 227,181 employees, resulting in a profit per employee of ₹583,918. HCLTech reported a net income of ₹17,361 million and also had 227,181 employees, resulting in a profit per employee of ₹76,419.  Comparing the two figures: - Wipro's profit per employee: ₹583,918  - HCLTech's profit per employee: ₹76,419   Wi  
  judge: The system's answer incorrectly states Wipro had a higher profit per employee and uses incorrect figures for both companies.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro gross cash about ₹54,300-55,200 crore (₹543,235 million or ₹551,809 million depending on the source) vs HCLTech ₹33,447 crore as of March 31, 2026. Either Wipro figure is acceptable.` | answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore ($3,527 million) [2][4], while HCLTech had gross cash of ₹33,288 crore ($3,510 million) [6].   Wipro had more gross cash than HCLTech by ₹159 crore.  
  judge: The system incorrectly states Wipro's gross cash as ₹33,447 crore, which is HCLTech's figure.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: As of September 30, 2026, Wipro had 227,181 employees [1], while HCLTech had 230,339 employees [2]. Therefore, HCLTech had 2,158 more employees than Wipro.  
  judge: The system's answer gives incorrect employee numbers for Wipro and reverses the comparison.
- **wrong** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  gold `It rose by 6,450, from 223,889 to 230,339.` | answer: HCLTech's total people count decreased from 223,889 on June 30, 2026 to 230,339 on September 30, 2026, resulting in a net addition of 6,450 employees during that period [1].  
  judge: The system incorrectly stated a decrease instead of an increase.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose slightly, about 0.4-0.5%. Attributable to shareholders: ₹131,354 million (₹131.4 billion) in FY25 to ₹131,974 million (₹132.0 billion) in FY26, up about ₹620 million. Profit for the period including non-controlling interests: ₹132,180 million to ₹132,655 million, up about ₹475 million. Either basis is acceptable, but mixing them (e.g. ₹131.4 billion to ₹132,655 million) is wrong.` | answer: Wipro's net income for the year ended March 31, 2025, was ₹131.4 billion ($1,537.0 million) [1]. For the year ended March 31, 2026, the net income was ₹132.7 billion ($1,606.0 million) [2].   The change in net income from FY25 to FY26 is an increase of ₹1.3 billion.  
  judge: The system's answer mixes figures from different bases and periods, and the cited passages do not support the figures given.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro's net income was ₹32.0 billion ($333.9 million) [1][3]. HCLTech's net income was ₹4,758 crore ($498 million) [2][6].   Converting HCLTech's net income to millions: ₹4,758 crore = $498 million (as stated).   Comparing the two figures: - Wipro: $333.9 million - HCLTech: $498 million  HCLTech earned more net income than Wipro by $498 million - $333.9 mi  
  judge: HCLTech's net income is incorrect and not supported by the cited passages.

## All answers

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: For the year ended March 31, 2026, Wipro reported a net income of ₹132,655 million and had 227,181 employees, resulting in a profit per employee of ₹583,918. HCLTech reported a net income of ₹17,361 million and also had 227,181 employees, resulting in a profit per employee of ₹76,419.  Comparing the two figures: - Wipro's profit per employee: ₹583,918  - HCLTech's profit per employee: ₹76,419   Wi
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore ($3,527 million) [2][4], while HCLTech had gross cash of ₹33,288 crore ($3,510 million) [6].   Wipro had more gross cash than HCLTech by ₹159 crore.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: For FY26, Wipro's revenue was ₹926.2 billion [1][3], while HCLTech's revenue was ₹130,144 crores, which is equivalent to ₹1,301.44 billion (since 1 crore = 10 million) [2][4].   Comparing the two: - Wipro: ₹926.2 billion - HCLTech: ₹1,301.44 billion  HCLTech's revenue was larger by approximately ₹375.24 billion.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: As of September 30, 2026, Wipro had 227,181 employees [1], while HCLTech had 230,339 employees [2]. Therefore, HCLTech had 2,158 more employees than Wipro.
- **wrong** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count decreased from 223,889 on June 30, 2026 to 230,339 on September 30, 2026, resulting in a net addition of 6,450 employees during that period [1].
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount was 243,044 for the quarter ended June 30, 2026 [3], and it decreased to 236,328 for the quarter ended September 30, 2026 [4]. Therefore, Wipro's total headcount changed by a decrease of 6,716 employees from June 2026 to September 2026.
- **correct** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: In the quarter ended September 30, 2026, Wipro had an attrition rate of 13.8% [1][5], while HCLTech had an attrition rate of 12.8% [2][4]. HCLTech's attrition was lower by 1.0%.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: Wipro's net income for the year ended March 31, 2025, was ₹131.4 billion ($1,537.0 million) [1]. For the year ended March 31, 2026, the net income was ₹132.7 billion ($1,606.0 million) [2].   The change in net income from FY25 to FY26 is an increase of ₹1.3 billion.
- **correct** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: For the year ended March 31, 2026, Wipro's net income was ₹132,655 million, which corresponds to a net profit margin of 14.3% (calculated as ₹132,655 million / ₹926,240 million) [1][3][5]. HCLTech's net income was ₹17,361 crore (or ₹173,610 million), resulting in a net profit margin of 13.3% (calculated as ₹17,361 crore / ₹130,144 crore) [2][4][9].   Thus, Wipro had the higher net profit margin in
- **correct** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: In FY26, Wipro's IT services segment revenue was $10,478.1 million, which decreased by 0.3% YoY [1]. HCLTech's US dollar revenue was $14,664 million, which increased by 6.0% YoY [2]. Therefore, HCLTech's US dollar revenue grew faster than Wipro's IT services revenue in FY26.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro's net income was ₹32.0 billion ($333.9 million) [1][3]. HCLTech's net income was ₹4,758 crore ($498 million) [2][6].   Converting HCLTech's net income to millions: ₹4,758 crore = $498 million (as stated).   Comparing the two figures: - Wipro: $333.9 million - HCLTech: $498 million  HCLTech earned more net income than Wipro by $498 million - $333.9 mi
