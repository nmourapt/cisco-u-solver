-- Navigate an existing tab to a URL.
-- Usage: osascript goto.applescript <url> [profile] [url-match]
-- Default url-match is "u.cisco.com" (the Cisco U path page).
on run argv
	set target to item 1 of argv
	set prof to "Work"
	if (count of argv) > 1 then set prof to item 2 of argv
	set urlMatch to "u.cisco.com"
	if (count of argv) > 2 then set urlMatch to item 3 of argv
	tell application "Ardia"
		focus profile prof
		delay 0.3
		repeat with x in tabs of profile prof
			set u to URL of x
			if u contains urlMatch then
				set URL of x to target
				return "navigated"
			end if
		end repeat
		return "NO MATCHING TAB for " & urlMatch
	end tell
end run
