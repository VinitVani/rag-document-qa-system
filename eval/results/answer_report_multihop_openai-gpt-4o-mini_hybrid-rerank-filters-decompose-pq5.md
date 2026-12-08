# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters+decompose-pq5`, k=6, set `multihop`. Judge: openai:gpt-4o. Generated 2026-12-08 14:54.

## Comparison and calculation questions (11)

| Correct | Partial | Wrong | Said not found | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|
| 27.3% | 0.0% | 54.5% | 18.2% | 45.5% | 0.0% |

## Answers that were not correct

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  gold `HCLTech. HCLTech about ₹7.3 lakh per employee (₹16,642 crore reported net income, or ₹17,361 crore excluding the labour-code charge, / 227,181 people = ₹7.3-7.6 lakh) vs Wipro about ₹5.45 lakh (₹132.0 billion / 242,156 employees). Either HCLTech basis is acceptable; figures within about 2% are acceptable.` | answer: For the fiscal year ended March 31, 2026, Wipro's operating income was ₹151,251 million, and it had a total of 246,990 employees [5][10]. HCLTech's profit before tax was ₹10,024 crores (which is ₹100,240 million), and it had 227,181 employees [3][4].   Now, converting HCLTech's profit to the same unit as Wipro's: ₹100,240 million = ₹100,240 million.  Calculating profit per employee: Wipro: ₹151,25  
  judge: The system used operating income and profit before tax instead of net income, leading to incorrect calculations and comparison.
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro gross cash about ₹54,300-55,200 crore (₹543,235 million or ₹551,809 million depending on the source) vs HCLTech ₹33,447 crore as of March 31, 2026. Either Wipro figure is acceptable.` | answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore [2], while HCLTech had gross cash of ₹33,447 crore [6]. Therefore, both companies had the same amount of gross cash at the end of FY26.  
  judge: The system incorrectly states Wipro's gross cash as ₹33,447 crore, which is HCLTech's figure.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  gold `5,989 more (Wipro total headcount 236,328 vs HCLTech total people count 230,339).` | answer: As of September 30, 2026, Wipro had 230,339 employees [2], while HCLTech had 227,181 employees [4].   To find the difference:  230,339 - 227,181 = 3,158.  Thus, Wipro had 3,158 more employees than HCLTech as of September 30, 2026.  
  judge: The system's answer uses incorrect figures for both Wipro and HCLTech.
- **wrong** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  gold `It rose by 6,450, from 223,889 to 230,339.` | answer: HCLTech's total people count decreased from 223,889 on June 30, 2026 to 230,339 on September 30, 2026, resulting in a net addition of 6,450 employees during that period [1][2].  
  judge: The system incorrectly stated a decrease instead of an increase in people count.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  gold `It rose about 0.5%, from ₹131.4 billion in FY25 to ₹132.0 billion in FY26 (about ₹0.6 billion more).` | answer: Wipro's net income for the year ended March 31, 2025, was ₹174,957 million, and for the year ended March 31, 2026, it was ₹131,974 million [8][10]. The change in net income from FY25 to FY26 is a decrease of ₹42,983 million.  
  judge: The system's figures for net income do not match the reference answer and are not supported by the cited passages.
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  gold `Wipro. Wipro about 14.3% (net income ₹132.0 billion / gross revenue ₹926.2 billion) vs HCLTech 13.3% as reported (₹17,361 crore / ₹130,144 crore; 12.8% on the ₹16,642 crore reported net income). Answering HCLTech is wrong.` | answer: The net profit margin for Wipro for the year ended March 31, 2026, is not provided in the sources. However, HCLTech's net profit margin can be inferred from its profit before tax of ₹10,024 crores and revenue of ₹130,144 crores for the same period, resulting in a net profit margin of approximately 7.7% [2][3]. Since Wipro's net profit margin is not available, I cannot provide a comparison.   I cou  
  judge: abstained
- **not_found** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  gold `HCLTech. HCLTech USD revenue $14,664 million, up 6.0% YoY, vs Wipro IT services segment revenue $10,478.1 million, down 0.3% YoY.` | answer: For the fiscal year ended March 31, 2026, Wipro's IT Services revenue was ₹921,153 million, which is approximately US$10,400 million (using an average exchange rate of ₹88.23 per US$) [5][3]. HCLTech's total revenue was ₹130,144 crore, which is approximately US$14,700 million (using an average exchange rate of ₹88.23 per US$) [4][10].   However, the specific growth rates for US dollar revenue are   
  judge: abstained
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  gold `HCLTech, by about ₹1,930 crore: HCLTech ₹5,132 crore vs Wipro ₹32.0 billion (₹3,200 crore). Figures within about 2% are acceptable.` | answer: For the quarter ended September 30, 2026, Wipro reported a net income of ₹42,047 million [3], while HCLTech reported a net income of ₹538 million [6].   To compare, we convert Wipro's net income to millions: ₹42,047 million = $2,583 million (using the conversion rate of ₹95.83 per US dollar) [3].   Thus, Wipro's net income in US dollars is $2,583 million, and HCLTech's is $538 million.   Wipro ear  
  judge: The system's figures for both companies are incorrect and not supported by the cited passages.

## All answers

- **wrong** `mh-01`: Which company had a bigger profit per employee in FY26, Wipro or HCLTech?  
  answer: For the fiscal year ended March 31, 2026, Wipro's operating income was ₹151,251 million, and it had a total of 246,990 employees [5][10]. HCLTech's profit before tax was ₹10,024 crores (which is ₹100,240 million), and it had 227,181 employees [3][4].   Now, converting HCLTech's profit to the same unit as Wipro's: ₹100,240 million = ₹100,240 million.  Calculating profit per employee: Wipro: ₹151,25
- **wrong** `mh-02`: Which company had more gross cash at the end of FY26, Wipro or HCLTech?  
  answer: At the end of FY26, Wipro had gross cash of ₹33,447 crore [2], while HCLTech had gross cash of ₹33,447 crore [6]. Therefore, both companies had the same amount of gross cash at the end of FY26.
- **correct** `mh-03`: Whose rupee revenue was larger in FY26, Wipro or HCLTech, and by roughly how much?  
  answer: For the fiscal year ended March 31, 2026, Wipro's revenue was ₹926,240 million [1], while HCLTech's revenue was ₹130,144 crores, which is equivalent to ₹1,301,440 million (since 1 crore = 10 million) [2].   HCLTech's revenue was larger than Wipro's by approximately ₹375,200 million.
- **wrong** `mh-04`: As of September 30, 2026, how many more employees did Wipro have than HCLTech?  
  answer: As of September 30, 2026, Wipro had 230,339 employees [2], while HCLTech had 227,181 employees [4].   To find the difference:  230,339 - 227,181 = 3,158.  Thus, Wipro had 3,158 more employees than HCLTech as of September 30, 2026.
- **wrong** `mh-05`: How did HCLTech's total people count change between June 30, 2026 and September 30, 2026?  
  answer: HCLTech's total people count decreased from 223,889 on June 30, 2026 to 230,339 on September 30, 2026, resulting in a net addition of 6,450 employees during that period [1][2].
- **correct** `mh-06`: By how much did Wipro's total headcount change from the June 2026 quarter to the September 2026 quarter?  
  answer: Wipro's total headcount was 243,044 for the quarter ended June 30, 2026 [3], and it decreased to 236,328 for the quarter ended September 30, 2026 [4]. The change in total headcount is a decrease of 6,716 employees.
- **correct** `mh-07`: Which company had lower attrition in the September 2026 quarter, Wipro or HCLTech, and by how much?  
  answer: Wipro's attrition for the twelve months ending September 30, 2026, was 13.8% [3]. HCLTech's attrition for the same period was 12.8% [4]. HCLTech had lower attrition by 1.0%.
- **wrong** `mh-08`: How much did Wipro's net income change from FY25 to FY26?  
  answer: Wipro's net income for the year ended March 31, 2025, was ₹174,957 million, and for the year ended March 31, 2026, it was ₹131,974 million [8][10]. The change in net income from FY25 to FY26 is a decrease of ₹42,983 million.
- **not_found** `mh-09`: Which company had the higher net profit margin in FY26, Wipro or HCLTech?  
  answer: The net profit margin for Wipro for the year ended March 31, 2026, is not provided in the sources. However, HCLTech's net profit margin can be inferred from its profit before tax of ₹10,024 crores and revenue of ₹130,144 crores for the same period, resulting in a net profit margin of approximately 7.7% [2][3]. Since Wipro's net profit margin is not available, I cannot provide a comparison.   I cou
- **not_found** `mh-10`: In FY26, whose US dollar revenue grew faster, Wipro's IT services or HCLTech's?  
  answer: For the fiscal year ended March 31, 2026, Wipro's IT Services revenue was ₹921,153 million, which is approximately US$10,400 million (using an average exchange rate of ₹88.23 per US$) [5][3]. HCLTech's total revenue was ₹130,144 crore, which is approximately US$14,700 million (using an average exchange rate of ₹88.23 per US$) [4][10].   However, the specific growth rates for US dollar revenue are 
- **wrong** `mh-11`: Which company earned more net income in the quarter ended September 30, 2026, Wipro or HCLTech, and by how much?  
  answer: For the quarter ended September 30, 2026, Wipro reported a net income of ₹42,047 million [3], while HCLTech reported a net income of ₹538 million [6].   To compare, we convert Wipro's net income to millions: ₹42,047 million = $2,583 million (using the conversion rate of ₹95.83 per US dollar) [3].   Thus, Wipro's net income in US dollars is $2,583 million, and HCLTech's is $538 million.   Wipro ear
