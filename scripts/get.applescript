-- Synchronous same-origin GET from the exam tab. Prints "<status>||<body>".
-- Usage: osascript get.applescript <path> [profile] [url-match]
-- Example: osascript get.applescript "api/v4/course_runs/1" Work ondemandelearning.cisco.com
on run argv
	set p to item 1 of argv
	set prof to "Work"
	if (count of argv) > 1 then set prof to item 2 of argv
	set urlMatch to "ondemandelearning.cisco.com"
	if (count of argv) > 2 then set urlMatch to item 3 of argv
	set js to "(()=>{const x=new XMLHttpRequest();x.open('GET'," & quote & p & quote & ",false);x.send();return x.status+String.fromCharCode(124,124)+x.responseText})()"
	tell application "Ardia"
		focus profile prof
		delay 0.3
		set t to missing value
		repeat with x in tabs of profile prof
			set u to URL of x
			if u contains urlMatch then
				set t to x
				exit repeat
			end if
		end repeat
		if t is missing value then return "NO MATCHING TAB for " & urlMatch
		focus t
		delay 0.3
		return execute t javascript js
	end tell
end run
