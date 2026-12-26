# Demo cases (mock, illustrative — not real patient data)

## Case 1: Hinglish ASHA visit
Transcript: "Aaj Sunita ke ghar gayi, BP 150/95 hai, dawai kal se band hai, parso phir check karna hai"
Register (mock): Sunita Devi, Village Rampur, previous BP 138/88, date 24 Dec
Expected: person Sunita, BP red-flagged high, medication gap flagged,
next step re-check in 2 days, escalation diagram.

## Case 2: Telugu facility report
Transcript: "Hostel block B lo water ravatledu, morning nunchi problem, plumber ki cheppali"
Expected: location Hostel Block B, issue no water since morning,
next step inform plumber, missing fields flagged.

## Case 3: Normal visit, no flags
Transcript: "Ramesh garu bagunnaru, BP 120/80, medicine regular ga teesukuntunnaru"
Expected: no red flags, routine close.
