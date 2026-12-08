# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters+decompose`, k=6, split `test`. Judge: openai:gpt-4o. Generated 2026-12-08 13:25.

## Gold questions (77)

| Correct | Partial | Wrong | Said not found | Answer match (code) | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|---:|
| 88.3% | 0.0% | 10.4% | 1.3% | 81.8% | 93.5% | 0.0% |

## Out-of-scope questions (20)

Correctly said not found: **95.0%**

## Answers that were not correct

- **not_found** `wipro-fy02-q2-11774-indian-gaap-cons-sept-01-p4-c0`: What is the amortization period Wipro uses for technical know-how in its Indian GAAP accounting policies for the quarter ended September 2001?  
  gold `six years` | answer: I could not find this in the documents.  
  judge: abstained
- **wrong** `wipro-fy19-q1-ifrs-financials-june-2018-p15-c1`: What was the total net carrying value of Wipro's intangible assets as at June 30, 2018?  
  gold `17,868` | answer: The total net carrying value of Wipro's intangible assets as at June 30, 2018, was ₹121,610 million [1].  
  judge: The system's answer gives the goodwill figure instead of intangible assets.
- **wrong** `wipro-fy24-integrated-annual-report-2023-24-p70-c2`: What did Wipro's per capita water consumption come down to in FY24, in litres per person per day?  
  gold `120 ltr/pax/day` | answer: Wipro's per capita water consumption for the fiscal year ended March 31, 2024, stood at 119 liters per capita per day (Lpcd) [1].  
  judge: The system answer states 119 Lpcd, but the reference answer is 120 ltr/pax/day.
- **wrong** `wipro-fy16-q2-11328-ifrs-press-release-q2-fy16-p1-c2`: What revenue range did Wipro guide for its IT Services business for the quarter ending December 31, 2015?  
  gold `1,841 million to $ 1,878 million` | answer: Wipro guided for its IT Services business revenue to be in the range of $1,875 million to $1,912 million for the quarter ending March 31, 2016 [1][2].  
  judge: The system provided guidance for the wrong quarter and different figures.
- **wrong** `wipro-fy12-q3-11476-ifrs-press-release-q3-fy-12-p6-c3`: What were Wipro's total liabilities in rupees millions as of December 31, 2011?  
  gold `156,555` | answer: Wipro's total liabilities as of December 31, 2011, were ₹58,931 million [3].  
  judge: The system answer gives loans and borrowings instead of total liabilities.
- **wrong** `hcltech-fy17-q3-earnings-presentation-dec-16-p18-c0`: What was HCLTech's annualized diluted GAAP EPS in INR for Q3 FY17?  
  gold `INR 58.63` | answer: HCLTech's annualized diluted GAAP EPS in INR for Q3 FY17 was ₹59, which is up 7.8% year-over-year [1][2].  
  judge: The system answer states ₹59, but the reference answer is INR 58.63, and the cited passage confirms INR 58.63.
- **wrong** `wipro-fy11-q1-11501-ifrs-financials-june-2010-p28-c1`: What was Wipro's profit for the period under IFRS for the three months ended June 30, 2010, in Rs millions?  
  gold `13,253` | answer: Wipro's profit for the period under IFRS for the three months ended June 30, 2010, was ₹13,186 million [4].  
  judge: The system's answer is different from the reference answer.
- **wrong** `hcltech-fy14-q3-q3-hcl-technologies-q3-fy14-earnings-conference-call-transcript-2014-p9-c1`: What was HCLTech's cash position at the end of Q3 FY14?  
  gold `1250 million` | answer: HCLTech's cash position at the end of Q3 FY14 was $151,907 million [2].  
  judge: The system's answer is faithful to the cited passage but does not match the reference answer.
- **wrong** `wipro-fy07-11088-wipro-ar-2006-07-part-1-p7-c1`: What was Wipro's diluted earnings per share in rupees for the year ended March 31, 2007?  
  gold `20.41` | answer: Wipro's diluted earnings per share for the year ended March 31, 2007, was ₹19.72 [4].  
  judge: The system's answer is different from the reference answer.

## Out-of-scope questions answered anyway

- `oos-06` What revenue did Wipro report for Q4 FY27?: Wipro reported IT Products segment revenue of ₹1.5 billion ($15.8 million) for Q4 FY27 [1]. The total revenue for the quarter is not provided in the sources.
