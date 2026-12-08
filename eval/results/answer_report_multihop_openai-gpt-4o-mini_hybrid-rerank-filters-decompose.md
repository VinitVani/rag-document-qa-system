# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters+decompose`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 14:53.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 36.4% | 0.0% | 36.4% | 27.3% | 63.6% | 0.0% |

## Answers that were not correct

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people = ₹7.3-7.6 lakh) vs Wipro about ₹5.45 lakh (₹132.0 billion / 242,156 employees). Either HCLTech basis is acceptable; figures within about 2% are acceptable.` | answer: For the fiscal year ended March 31, 2026, Wipro's operating income was ₹151,251 million, and it had a total of 246,990 employees [1][10]. HCLTech's profit before tax was ₹10,024 crores (which is ₹100,240 million), with a total employee count of 227,181 [3][4].   Now, converting HCLTech's profit before tax to the same unit as Wipro's: ₹100,240 million = ₹100,240 million.  Calculating profit per emp  
  judge: The system used profit before tax instead of net income and incorrect employee numbers.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro gross cash about ₹54,300-55,200 crore (₹543,235 million or ₹551,809 million depending on the source) vs HCLTech ₹33,447 crore as of March 31, 2026. Either Wipro figure is acceptable.` | answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore [2], while HCLTech had gross cash of ₹33,288 crore [4].   Comparing the two figures, Wipro's gross cash is ₹33,447 crore, and HCLTech's gross cash is ₹33,288 crore. Therefore, Wipro had more gross cash than HCLTech at the end of FY26.  
  judge: The system incorrectly states Wipro's gross cash as ₹33,447 crore, which is HCLTech's figure.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: As of September 30, 2026, Wipro had 85,928 employees [1], while HCLTech had 230,339 employees [2].   To compare: Wipro: 85,928 employees HCLTech: 230,339 employees  HCLTech had 144,411 more employees than Wipro.  
  judge: The system's Wipro employee count is incorrect and not found in the cited passage.
- **not_found** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose about 0.5%, from ₹131.4 billion in FY25 to ₹132.0 billion in FY26 (about ₹0.6 billion more).` | answer: I could not find this in the documents.  
  judge: abstained
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro about 14.3% (net income ₹132.0 billion / gross revenue ₹926.2 billion) vs HCLTech 13.3% as reported (₹17,361 crore / ₹130,144 crore; 12.8% on the ₹16,642 crore reported net income). Answering HCLTech is wrong.` | answer: For the fiscal year ended March 31, 2026, Wipro's operating profit as a percentage of revenue was 16.30% [1][4], while HCLTech's net profit margin was not explicitly stated in the provided sources. Therefore, I could not find this in the documents.  
  judge: abstained
- **wrong** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  gold `HCLTech. HCLTech USD revenue $14,664 million, up 6.0% YoY, vs Wipro IT services segment revenue $10,478.1 million, down 0.3% YoY.` | answer: For the fiscal year ended March 31, 2026, Wipro's IT Services revenue was ₹921,153 million, which is approximately US$10,400 million (using an average exchange rate of ₹88.23 per US$) [5][3]. HCLTech's total revenue was ₹130,144 million, which is approximately US$1,477 million (using an average exchange rate of ₹88.23 per US$) [4][3].  Wipro's IT Services revenue grew by 3.71% compared to the prev  
  judge: System answer gives incorrect USD revenue figures and growth rates for both companies.
- **not_found** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro reported a profit before tax of ₹42,047 million [3], while HCLTech reported a profit before tax of ₹677 million [6].   To compare net income, we need to consider that the profit before tax figures do not account for income tax expenses. However, since the sources do not provide the exact net income figures after tax for both companies, I cannot deter  
  judge: abstained

## All answers

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: For the fiscal year ended March 31, 2026, Wipro's operating income was ₹151,251 million, and it had a total of 246,990 employees [1][10]. HCLTech's profit before tax was ₹10,024 crores (which is ₹100,240 million), with a total employee count of 227,181 [3][4].   Now, converting HCLTech's profit before tax to the same unit as Wipro's: ₹100,240 million = ₹100,240 million.  Calculating profit per emp
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore [2], while HCLTech had gross cash of ₹33,288 crore [4].   Comparing the two figures, Wipro's gross cash is ₹33,447 crore, and HCLTech's gross cash is ₹33,288 crore. Therefore, Wipro had more gross cash than HCLTech at the end of FY26.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: For the fiscal year ended March 31, 2026, Wipro's revenue was ₹926,240 million [1], while HCLTech's revenue was ₹130,144 crores, which is equivalent to ₹1,301,440 million (since 1 crore = 10 million) [2][6].   Comparing the two: - Wipro: ₹926,240 million - HCLTech: ₹1,301,440 million  HCLTech's revenue was larger than Wipro's by approximately ₹375,200 million.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: As of September 30, 2026, Wipro had 85,928 employees [1], while HCLTech had 230,339 employees [2].   To compare: Wipro: 85,928 employees HCLTech: 230,339 employees  HCLTech had 144,411 more employees than Wipro.
- **correct** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count was 223,889 on June 30, 2026, and increased to 230,339 on September 30, 2026 [1][2]. This represents a net addition of 6,450 employees during that period.
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount was 243,044 for the quarter ended June 30, 2026 [3], and it decreased to 236,328 for the quarter ended September 30, 2026 [4]. The change in total headcount from June 2026 to September 2026 is a decrease of 6,716 employees.
- **correct** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: Wipro's attrition for the quarter ended September 30, 2026, was 13.8% [3]. HCLTech's attrition for the same period was 12.8% [4]. HCLTech had lower attrition by 1.0%.
- **not_found** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: I could not find this in the documents.
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: For the fiscal year ended March 31, 2026, Wipro's operating profit as a percentage of revenue was 16.30% [1][4], while HCLTech's net profit margin was not explicitly stated in the provided sources. Therefore, I could not find this in the documents.
- **wrong** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: For the fiscal year ended March 31, 2026, Wipro's IT Services revenue was ₹921,153 million, which is approximately US$10,400 million (using an average exchange rate of ₹88.23 per US$) [5][3]. HCLTech's total revenue was ₹130,144 million, which is approximately US$1,477 million (using an average exchange rate of ₹88.23 per US$) [4][3].  Wipro's IT Services revenue grew by 3.71% compared to the prev
- **not_found** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro reported a profit before tax of ₹42,047 million [3], while HCLTech reported a profit before tax of ₹677 million [6].   To compare net income, we need to consider that the profit before tax figures do not account for income tax expenses. However, since the sources do not provide the exact net income figures after tax for both companies, I cannot deter
