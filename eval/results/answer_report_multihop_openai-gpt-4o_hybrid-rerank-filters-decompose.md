# Answer evaluation

LLM `openai:gpt-4o`, retrieval `hybrid+rerank+filters+decompose`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 15:49.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 54.5% | 9.1% | 36.4% | 0.0% | 63.6% | 0.0% |

## Answers that were not correct

- **partial** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3-7.6 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people) vs Wipro about ₹5.45-5.48 lakh (₹131,974 million attributable to shareholders, or ₹132,655 million profit for the period, / 242,156 employees). Any of these bases is acceptable; figures within about 2% are acceptable.` | answer: To determine the profit per employee for FY26, we need the net income and the total employee count for each company.  For Wipro: - Net Income for the year ended March 31, 2026, is ₹132,655 million [1]. - The total employee count is not provided in the sources.  For HCLTech: - Net Income for FY26 is ₹17,361 crore, which is ₹173,610 million [8]. - Total People Count as of March 31, 2026, is 227,181   
  judge: The system found HCLTech's figures but not Wipro's employee count, making it unable to compare.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro gross cash about ₹54,300-55,200 crore (₹543,235 million or ₹551,809 million depending on the source) vs HCLTech ₹33,447 crore as of March 31, 2026. Either Wipro figure is acceptable.` | answer: HCLTech had more gross cash at the end of FY26, with ₹33,447 crore [4]. I could not find the gross cash figure for Wipro in the documents.  
  judge: The system incorrectly stated HCLTech had more cash and did not find Wipro's figure.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: As of September 30, 2026, Wipro had a total headcount of 243,044 employees [5], while HCLTech had 230,339 employees [2]. Therefore, Wipro had 243,044 - 230,339 = 12,705 more employees than HCLTech.  
  judge: The system's answer gives a different employee difference than the reference.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose slightly, about 0.4-0.5%. Attributable to shareholders: ₹131,354 million (₹131.4 billion) in FY25 to ₹131,974 million (₹132.0 billion) in FY26, up about ₹620 million. Profit for the period including non-controlling interests: ₹132,180 million to ₹132,655 million, up about ₹475 million. Either basis is acceptable, but mixing them (e.g. ₹131.4 billion to ₹132,655 million) is wrong.` | answer: Wipro's net income for FY25 was ₹131.4 billion [1]. For FY26, the net income was ₹132,655 million [2]. The change in net income from FY25 to FY26 is ₹132,655 million - ₹131,400 million = ₹1,255 million.  
  judge: The system mixed figures from different bases: ₹131.4 billion and ₹132,655 million.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro's net income was ₹32.0 billion [1]. HCLTech's net income for the same period was $538 million [6].   To compare, we need to convert Wipro's net income to USD using the exchange rate provided: US$1 = ₹95.83 [3].   Wipro's net income in USD is ₹32.0 billion / 95.83 = $3,339,246,582 million.  Now, comparing the two: - Wipro: $3,339,246,582 million - HCL  
  judge: The system incorrectly calculated Wipro's net income in USD and concluded Wipro earned more.

## All answers

- **partial** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: To determine the profit per employee for FY26, we need the net income and the total employee count for each company.  For Wipro: - Net Income for the year ended March 31, 2026, is ₹132,655 million [1]. - The total employee count is not provided in the sources.  For HCLTech: - Net Income for FY26 is ₹17,361 crore, which is ₹173,610 million [8]. - Total People Count as of March 31, 2026, is 227,181 
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: HCLTech had more gross cash at the end of FY26, with ₹33,447 crore [4]. I could not find the gross cash figure for Wipro in the documents.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: Wipro's rupee revenue for FY26 was ₹926.2 billion [1]. HCLTech's rupee revenue for the same period was ₹130,144 crore, which is equivalent to ₹1,301.44 billion (since 1 crore = 10 million) [2].   To compare:  - Wipro: ₹926.2 billion - HCLTech: ₹1,301.44 billion  HCLTech's rupee revenue was larger by ₹375.2 billion.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: As of September 30, 2026, Wipro had a total headcount of 243,044 employees [5], while HCLTech had 230,339 employees [2]. Therefore, Wipro had 243,044 - 230,339 = 12,705 more employees than HCLTech.
- **correct** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count increased from 223,889 on June 30, 2026, to 230,339 on September 30, 2026, which is a net addition of 6,450 employees [1].
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount decreased from 243,044 in the June 2026 quarter to 236,328 in the September 2026 quarter [3][4]. The change in headcount is 243,044 - 236,328 = 6,716.
- **correct** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: In the September 2026 quarter, Wipro had a voluntary attrition rate of 13.8% [1], while HCLTech had an attrition rate of 12.8% [6]. Therefore, HCLTech had a lower attrition rate by 1.0 percentage point.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: Wipro's net income for FY25 was ₹131.4 billion [1]. For FY26, the net income was ₹132,655 million [2]. The change in net income from FY25 to FY26 is ₹132,655 million - ₹131,400 million = ₹1,255 million.
- **correct** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: To determine the net profit margin, we need the net income and revenue for each company for FY26.  For Wipro: - Net income for FY26 was ₹132,000 million [2]. - Revenue for FY26 was ₹926,240 million [5]. - Net profit margin = (Net income / Revenue) * 100 = 14.3%.  For HCLTech: - Net income for FY26 was ₹17,361 crore, which is ₹173,610 million [4]. - Revenue for FY26 was ₹130,144 crore, which is ₹1,
- **correct** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: In FY26, Wipro's IT services segment revenue in US dollars decreased by 0.3% year-over-year [1]. In contrast, HCLTech's US dollar revenue increased by 6.0% year-over-year [2]. Therefore, HCLTech's US dollar revenue grew faster than Wipro's IT services revenue in FY26.
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro's net income was ₹32.0 billion [1]. HCLTech's net income for the same period was $538 million [6].   To compare, we need to convert Wipro's net income to USD using the exchange rate provided: US$1 = ₹95.83 [3].   Wipro's net income in USD is ₹32.0 billion / 95.83 = $3,339,246,582 million.  Now, comparing the two: - Wipro: $3,339,246,582 million - HCL
