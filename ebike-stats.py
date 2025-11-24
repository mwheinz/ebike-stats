#!python3

import sys
import logging
import pprint
from math import floor
from fit_tool.fit_file import FitFile
from fit_tool.profile.messages.record_message import RecordMessage
from fit_tool.profile.messages.record_message import DefinitionMessage
from fit_tool.profile.messages.session_message import SessionMessage
from fit_tool.utils.logging import logger

logger.setLevel(logging.ERROR)

if (len(sys.argv) <= 1) :
    print("You must provide one or more source files.")
    exit(-1)

i=0
for fn in sys.argv:
	i = i + 1
	if i <= 1:
		continue

	app_fit = FitFile.from_file(fn)

	records = []
	assistmode = 0 
	assisttime = 0
	assistdistance = 0
	assistclimb = 0
	totalclimb = 0
	moving = 0

	print("\n%s:" % (fn))

	previous = None
	for record in app_fit.records:
		message = record.message

		if isinstance(message, SessionMessage):
			selapsedtime = message.total_elapsed_time
			selapsedmin = floor(selapsedtime / 60)
			selapsedhour = floor(selapsedmin / 60)
			selapsedsec = selapsedtime - (selapsedmin * 60)
			selapsedmin = selapsedmin - (selapsedhour * 60)

			stimertime = message.total_timer_time
			stimermin = floor(stimertime / 60)
			stimerhour = floor(stimermin / 60)
			stimersec = stimertime - (stimermin * 60)
			stimermin = stimermin - (stimerhour * 60)

			print("Session data:")
			print("\tMoving Time = %02i:%02i:%02i, Elapsed Time: %02i:%02i:%02i, Total Distance = %3.2F mi" %
				 (stimerhour, stimermin, stimersec,
				  selapsedhour, selapsedmin, selapsedsec,
				  message.total_distance / 1609.340))

			print("\tTotal Climb = %6.2f ft" % (message.total_ascent * 3.28084))

		try:
			if not isinstance(message, RecordMessage):
				continue

			records.append(message)
			if type(previous) != type(None):
				# Skip over pauses. Samples when moving happen at 1 second
				# intervals. A time difference > 1000 indicates the bike
				# was stopped for all but 1 second of that time, so ignore
				# the actual difference in the time stamps.
				# moving += 1000
				if (message.timestamp - previous.timestamp) > 1000:
					moving += 1000
				else:
					moving += (message.timestamp - previous.timestamp)
							
				# capture assisted riding.
				if isinstance(message.ebike_assist_mode,int) and message.ebike_assist_mode > 0:
					# Toggle assist mode on.
					if assistmode == 0:
						assistmode = 1
						assiststart = message
					if (message.timestamp - previous.timestamp) > 1000:
						assisttime += 1000
					else:
						assisttime += (message.timestamp - previous.timestamp)
				elif assistmode != 0:
					# Toggle assist mode off again. Calculate the
					# time and distance 
					#assisttime += (message.timestamp - assiststart.timestamp) MWH
					assistdistance += (message.distance - assiststart.distance)
					assistmode = 0

				# capture total and assisted hill climbing.
				if previous.altitude < message.altitude:
					totalclimb += message.altitude - previous.altitude
					if (assistmode > 0):
						assistclimb += message.altitude - previous.altitude
		except:
			# sys.exit("Failed to parse record %i" %(i))
			print("Failed to parse record %i, type %s" %(i), type(message))
			pass
			
		previous = message

	if (assistmode != 0) and (message.name == "record"):
		# The ride ended with assist turned on.
		# Note the assumption that message was the last valid message.
		# assisttime += (message.timestamp - assiststart.timestamp) MWH
		assisttime += 1000
		assistdistance += (message.distance - assiststart.distance)
		assistmode = 0

	starttime = records[0].timestamp
	endtime = records[-1].timestamp
	elapsed = (endtime - starttime)
	distance = records[-1].distance

	assistsec = floor(assisttime / 1000)
	assistmin = floor(assistsec / 60)
	assisthour = floor(assistmin / 60)
	assistsec = assistsec - (assistmin * 60)
	assistmin = assistmin - (assisthour * 60)

	elapsedsec = floor(elapsed / 1000)
	elapsedmin = floor(elapsedsec / 60)
	elapsedhour = floor(elapsedmin / 60)
	elapsedsec = elapsedsec - (elapsedmin * 60)
	elapsedmin = elapsedmin - (elapsedhour * 60)

	movingsec = floor(moving / 1000)
	movingmin = floor(movingsec / 60)
	movinghour = floor(movingmin / 60)
	movingsec = movingsec - (movingmin * 60)
	movingmin = movingmin - (movinghour * 60)

	print("Derived data:")
	print("\tMoving Time = %02i:%02i:%02i, Elapsed Time = %02i:%02i:%02i, Total Distance = %3.2F mi" %
		(movinghour, movingmin, movingsec, elapsedhour, elapsedmin, elapsedsec, distance / 1609.340))

	if (assistdistance != 0):
		print("\tAssist Time = %02i:%02i:%02i (%3.2f%%), Assist Distance = %3.2f mi (%3.2f%%)" %
			(assisthour, assistmin, assistsec, assisttime / elapsed * 100.0, assistdistance / 1609.340, assistdistance / distance * 100.0))
	else:
		print("\tAssist Time = 00:00:00 (0.0%%), Assist Distance = 0 mi (0.0%%)")

	if (assistclimb != 0):
		print("\tAssist Climb = %6.2f ft (%3.2f%%), Total Climb = %6.2f ft" % ((assistclimb * 3.28084), (assistclimb/totalclimb * 100.0), (totalclimb * 3.28084)))
	else:
		print("\tAssist Climb = 0 ft (0.0%%), Total Climb = 0 ft")
