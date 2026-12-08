# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 14:53.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 45.5% | 0.0% | 45.5% | 0.0% | 54.5% | 0.0% |

## Answers that were not correct

- **not_found** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people = ₹7.3-7.6 lakh) vs Wipro about ₹5.45 lakh (₹132.0 billion / 242,156 employees). Either HCLTech basis is acceptable; figures within about 2% are acceptable.` | answer: For FY26, HCLTech reported a net income of ₹16,642 crores [1], while Wipro reported a profit for the year of ₹132,655 million (or ₹13,265.5 crores) [2].   To compare profit per employee, I need the number of employees for both companies, which is not provided in the sources. Therefore, I cannot calculate the profit per employee for either company.  
  judge: The system did not provide an answer due to missing employee numbers.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: As of September 30, 2026, Wipro had 248,000 employees [2], while HCLTech had 230,339 employees [3].   To find the difference:  248,000 - 230,339 = 17,661.  Wipro had 17,661 more employees than HCLTech as of September 30, 2026.  
  judge: The system's Wipro employee count is not found in the cited passages.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose about 0.5%, from ₹131.4 billion in FY25 to ₹132.0 billion in FY26 (about ₹0.6 billion more).` | answer: Wipro's net income for FY25 was ₹131,400 million, and for FY26 it was ₹132,655 million. This represents a change of +₹1,255 million, which is an increase of approximately 0.9% from FY25 to FY26 [1][2][6].  
  judge: The system's answer gives a different change amount and percentage than the reference.
- **wrong** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro about 14.3% (net income ₹132.0 billion / gross revenue ₹926.2 billion) vs HCLTech 13.3% as reported (₹17,361 crore / ₹130,144 crore; 12.8% on the ₹16,642 crore reported net income). Answering HCLTech is wrong.` | answer: In FY26, HCLTech reported a net income of ₹16,642 crores with a net profit margin of 12.8% (calculated as ₹16,642 crores net income / ₹130,144 crores revenue) [1][5]. Wipro's net income for FY26 was not explicitly stated in the sources, but its adjusted operating margin was 17.2% [4][6]. Therefore, I cannot determine Wipro's net profit margin without the net income figure.   Thus, HCLTech's net pr  
  judge: The system incorrectly states Wipro's net profit margin cannot be determined, while the reference answer provides it.
- **wrong** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  gold `HCLTech. HCLTech USD revenue $14,664 million, up 6.0% YoY, vs Wipro IT services segment revenue $10,478.1 million, down 0.3% YoY.` | answer: In FY26, Wipro's IT services revenue was $10.5 billion, which declined by 1.6% in constant currency [2]. HCLTech's revenue for the year was $620 million from Advanced AI, but the overall revenue growth was 3.9% YoY [1][5].   Since Wipro's IT services revenue declined while HCLTech's revenue grew, HCLTech's revenue grew faster in FY26.  
  judge: The system's answer gives incorrect growth rates and figures for both companies.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro reported a net income of ₹40,645 million [6], while HCLTech reported a net income of ₹538 million [5].   To compare, we convert HCLTech's net income to the same unit as Wipro's: ₹538 million is equivalent to ₹53.8 crore (since 1 crore = 10 million).   Thus, Wipro earned more net income than HCLTech by ₹40,645 million - ₹53.8 million = ₹40,591.2 milli  
  judge: The system's figures for both companies are incorrect and not supported by the cited passages.

## All answers

- **not_found** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: For FY26, HCLTech reported a net income of ₹16,642 crores [1], while Wipro reported a profit for the year of ₹132,655 million (or ₹13,265.5 crores) [2].   To compare profit per employee, I need the number of employees for both companies, which is not provided in the sources. Therefore, I cannot calculate the profit per employee for either company.
- **correct** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: At the end of FY26, Wipro had gross cash of ₹551,809 million [2], while HCLTech had gross cash of ₹33,447 crore, which is equivalent to ₹334,470 million (since 1 crore = 10 million) [1].   Comparing the two figures: - Wipro: ₹551,809 million - HCLTech: ₹334,470 million  Wipro had more gross cash than HCLTech at the end of FY26.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: In FY26, HCLTech reported a revenue of ₹130,144 crores [1][5], while Wipro reported a revenue of ₹928,093 million, which is equivalent to ₹92,809.3 crores (since 1 crore = 10 million) [4][6].   Comparing the two: - HCLTech: ₹130,144 crores - Wipro: ₹92,809.3 crores  HCLTech's revenue was larger by approximately ₹37,334.7 crores in FY26.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: As of September 30, 2026, Wipro had 248,000 employees [2], while HCLTech had 230,339 employees [3].   To find the difference:  248,000 - 230,339 = 17,661.  Wipro had 17,661 more employees than HCLTech as of September 30, 2026.
- **correct** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count increased from 223,889 on June 30, 2026 to 230,339 on September 30, 2026, which is an increase of 6,450 employees during that period [1].
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount for the quarter ended June 30, 2026, was 243,044 [2], and for the quarter ended September 30, 2026, it was 236,328 [5]. The change in total headcount from June 2026 to September 2026 is a decrease of 6,716 employees.
- **correct** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: In the quarter ended September 30, 2026, HCLTech reported an attrition rate of 12.8% [1], while Wipro reported an attrition rate of 13.8% [6]. HCLTech had lower attrition by 1.0%.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: Wipro's net income for FY25 was ₹131,400 million, and for FY26 it was ₹132,655 million. This represents a change of +₹1,255 million, which is an increase of approximately 0.9% from FY25 to FY26 [1][2][6].
- **wrong** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: In FY26, HCLTech reported a net income of ₹16,642 crores with a net profit margin of 12.8% (calculated as ₹16,642 crores net income / ₹130,144 crores revenue) [1][5]. Wipro's net income for FY26 was not explicitly stated in the sources, but its adjusted operating margin was 17.2% [4][6]. Therefore, I cannot determine Wipro's net profit margin without the net income figure.   Thus, HCLTech's net pr
- **wrong** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: In FY26, Wipro's IT services revenue was $10.5 billion, which declined by 1.6% in constant currency [2]. HCLTech's revenue for the year was $620 million from Advanced AI, but the overall revenue growth was 3.9% YoY [1][5].   Since Wipro's IT services revenue declined while HCLTech's revenue grew, HCLTech's revenue grew faster in FY26.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro reported a net income of ₹40,645 million [6], while HCLTech reported a net income of ₹538 million [5].   To compare, we convert HCLTech's net income to the same unit as Wipro's: ₹538 million is equivalent to ₹53.8 crore (since 1 crore = 10 million).   Thus, Wipro earned more net income than HCLTech by ₹40,645 million - ₹53.8 million = ₹40,591.2 milli
