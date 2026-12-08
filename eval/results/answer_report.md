# Answer evaluation

LLM `openai:gpt-4o-mini`, retrieval `hybrid+rerank+filters+decompose`, k=6, split `test`. Judge: openai:gpt-4o. Generated 2026-12-08 13:32.

## Gold questions (77)

| Correct | Partial | Wrong | Said not found | Answer match (code) | Faithful | Uncited |
|---:|---:|---:|---:|---:|---:|---:|
| 85.7% | 1.3% | 10.4% | 2.6% | 81.8% | 93.5% | 0.0% |

## Out-of-scope questions (20)

Correctly said not found: **100.0%**

## Answers that were not correct

- **not_found** `wipro-fy02-q2-11774-indian-gaap-cons-sept-01-p4-c0`: What is the amortization period Wipro uses for technical know-how in its Indian GAAP accounting policies for the quarter ended September 2001?  
  gold `six years` | answer: I could not find this in the documents.  
  judge: abstained
- **not_found** `wipro-fy19-q1-ifrs-financials-june-2018-p15-c1`: What was the total net carrying value of Wipro's intangible assets as at June 30, 2018?  
  gold `17,868` | answer: I could not find this in the documents.  
  judge: abstained
- **wrong** `wipro-fy24-integrated-annual-report-2023-24-p70-c2`: What did Wipro's per capita water consumption come down to in FY24, in litres per person per day?  
  gold `120 ltr/pax/day` | answer: Wipro's per capita water consumption for the fiscal year ended March 31, 2024, stood at 119 liters per capita per day (Lpcd) [1].  
  judge: The system answer states 119 Lpcd, but the reference answer is 120 ltr/pax/day.
- **wrong** `wipro-fy16-q2-11328-ifrs-press-release-q2-fy16-p1-c2`: What revenue range did Wipro guide for its IT Services business for the quarter ending December 31, 2015?  
  gold `1,841 million to $ 1,878 million` | answer: Wipro guided for its IT Services business revenue to be in the range of $1,875 million to $1,912 million for the quarter ending March 31, 2016 [1][2].  
  judge: The system provided guidance for the wrong quarter and different figures.
- **wrong** `wipro-fy20-wipro-interactive-annual-report-2019-2020-p168-c0`: What was Wipro's balance of demand deposits within cash and cash equivalents as at March 31, 2020?  
  gold `90,970` | answer: Wipro's balance of demand deposits within cash and cash equivalents as at March 31, 2020, was ₹110,412 million [6].  
  judge: The system answer gives 110,412, but the reference answer is 90,970.
- **partial** `wipro-fy05-q4-11712-indian-gaap-mar-05-consolidated-p17-c3`: What was Wipro's un-provided liability for the Section 10A related income tax demands as of March 2005?  
  gold `Rs. 4737.95 Mn` | answer: Wipro's un-provided liability for the Section 10A related income tax demands as of March 2005 was ₹4,738 million [2][3].  
  judge: The system's answer rounds the figure to ₹4,738 million, which is not faithful to the cited passage stating Rs. 4,737.95 Mn.
- **wrong** `wipro-fy12-q3-11476-ifrs-press-release-q3-fy-12-p6-c3`: What were Wipro's total liabilities in rupees millions as of December 31, 2011?  
  gold `156,555` | answer: Wipro's total liabilities as of December 31, 2011, were ₹58,931 million [3].  
  judge: The system answer gives a figure for loans and borrowings, not total liabilities.
- **wrong** `hcltech-fy17-q3-earnings-presentation-dec-16-p18-c0`: What was HCLTech's annualized diluted GAAP EPS in INR for Q3 FY17?  
  gold `INR 58.63` | answer: HCLTech's annualized diluted GAAP EPS in INR for Q3 FY17 was ₹59, which is up 7.8% year-over-year [1][2].  
  judge: The system's answer of ₹59 does not match the reference answer of INR 58.63 and is not supported by the cited passages.
- **wrong** `wipro-fy11-q1-11501-ifrs-financials-june-2010-p28-c1`: What was Wipro's profit for the period under IFRS for the three months ended June 30, 2010, in Rs millions?  
  gold `13,253` | answer: Wipro's profit for the period under IFRS for the three months ended June 30, 2010, was ₹13,186 million [4].  
  judge: The system's answer is different from the reference answer.
- **wrong** `hcltech-fy14-q3-q3-hcl-technologies-q3-fy14-earnings-conference-call-transcript-2014-p9-c1`: What was HCLTech's cash position at the end of Q3 FY14?  
  gold `1250 million` | answer: HCLTech's cash position at the end of Q3 FY14 was $151,907 million [2].  
  judge: The system's answer is incorrect as it states $151,907 million instead of 1250 million, but the figure is faithfully cited from the passage.
- **wrong** `wipro-fy07-11088-wipro-ar-2006-07-part-1-p7-c1`: What was Wipro's diluted earnings per share in rupees for the year ended March 31, 2007?  
  gold `20.41` | answer: Wipro's diluted earnings per share for the year ended March 31, 2007, were ₹19.72 [4].  
  judge: The system's answer is different from the reference answer.

## Out-of-scope questions answered anyway

