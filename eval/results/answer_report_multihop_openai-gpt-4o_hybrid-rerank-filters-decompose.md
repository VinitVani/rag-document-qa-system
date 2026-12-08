# Answer evaluation

LLM `openai:gpt-4o`, retrieval `hybrid+rerank+filters+decompose`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 14:53.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 27.3% | 9.1% | 9.1% | 45.5% | 100.0% | 9.1% |

## Answers that were not correct

- **not_found** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people = ₹7.3-7.6 lakh) vs Wipro about ₹5.45 lakh (₹132.0 billion / 242,156 employees). Either HCLTech basis is acceptable; figures within about 2% are acceptable.` | answer: To determine the profit per employee for FY26, we need the profit and the number of employees for each company. However, the sources do not provide the profit figures for either Wipro or HCLTech for FY26. Therefore, I cannot calculate the profit per employee for either company.  
  judge: The system correctly stated it could not find the answer.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro gross cash about ₹54,300-55,200 crore (₹543,235 million or ₹551,809 million depending on the source) vs HCLTech ₹33,447 crore as of March 31, 2026. Either Wipro figure is acceptable.` | answer: HCLTech had more gross cash at the end of FY26. HCLTech's gross cash was ₹33,447 crore for the year ended March 2026 [2]. I could not find Wipro's gross cash figure in the documents.  
  judge: The system incorrectly stated HCLTech had more cash and did not find Wipro's figure.
- **not_found** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: I could not find this in the documents.  
  judge: abstained
- **not_found** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by 1.0 percentage point: HCLTech LTM attrition 12.8% vs Wipro voluntary trailing-12-month attrition 13.8%.` | answer: I could not find this in the documents.  
  judge: abstained
- **not_found** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose about 0.5%, from ₹131.4 billion in FY25 to ₹132.0 billion in FY26 (about ₹0.6 billion more).` | answer: I could not find this in the documents.  
  judge: abstained
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro about 14.3% (net income ₹132.0 billion / gross revenue ₹926.2 billion) vs HCLTech 13.3% as reported (₹17,361 crore / ₹130,144 crore; 12.8% on the ₹16,642 crore reported net income). Answering HCLTech is wrong.` | answer: To determine the net profit margin, we need both net profit and revenue figures for FY26 for each company. However, the sources do not provide the net profit for either Wipro or HCLTech for FY26. Therefore, I could not find this in the documents.  
  judge: abstained
- **not_found** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  gold `HCLTech. HCLTech USD revenue $14,664 million, up 6.0% YoY, vs Wipro IT services segment revenue $10,478.1 million, down 0.3% YoY.` | answer: I could not find this in the documents.  
  judge: abstained
- **partial** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro's net income is not directly provided in the sources. However, HCLTech's net income for the same period is $538 million [6]. Without Wipro's net income figure, I cannot determine which company earned more net income or by how much.  
  judge: HCLTech's net income is correct and faithful, but Wipro's net income is missing.

## All answers

- **not_found** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: To determine the profit per employee for FY26, we need the profit and the number of employees for each company. However, the sources do not provide the profit figures for either Wipro or HCLTech for FY26. Therefore, I cannot calculate the profit per employee for either company.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: HCLTech had more gross cash at the end of FY26. HCLTech's gross cash was ₹33,447 crore for the year ended March 2026 [2]. I could not find Wipro's gross cash figure in the documents.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: In FY26, Wipro's revenue was ₹926,240 million [1], and HCLTech's revenue was ₹130,144 crores [2]. Converting HCLTech's revenue to millions: ₹130,144 crores = ₹1,301,440 million. Therefore, HCLTech's revenue was ₹1,301,440 million. HCLTech's revenue was larger than Wipro's by ₹375,200 million.
- **not_found** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: I could not find this in the documents.
- **correct** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count increased from 223,889 on June 30, 2026, to 230,339 on September 30, 2026 [1].
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount decreased from 243,044 in the June 2026 quarter to 236,328 in the September 2026 quarter [3][4]. The change in headcount is 243,044 - 236,328 = 6,716.
- **not_found** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: I could not find this in the documents.
- **not_found** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: I could not find this in the documents.
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: To determine the net profit margin, we need both net profit and revenue figures for FY26 for each company. However, the sources do not provide the net profit for either Wipro or HCLTech for FY26. Therefore, I could not find this in the documents.
- **not_found** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: I could not find this in the documents.
- **partial** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro's net income is not directly provided in the sources. However, HCLTech's net income for the same period is $538 million [6]. Without Wipro's net income figure, I cannot determine which company earned more net income or by how much.
