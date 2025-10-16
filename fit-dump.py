#!python3

import sys
import argparse
import logging
import pprint
import var_dump
from math import floor
from fit_tool.fit_file import FitFile
from fit_tool.profile.messages.record_message import RecordMessage
from fit_tool.profile.messages.record_message import DefinitionMessage
from fit_tool.utils.logging import logger

logger.setLevel(logging.ERROR)

parser=argparse.ArgumentParser(prog="ebike-stats")
group = parser.add_mutually_exclusive_group()
group.add_argument("-l","--listtags",action="store_true",help="List all the tags found in the fit file.")
group.add_argument("-d","--dump",action="store_true",help="Dumps all the tags found in the fit file.")
group.add_argument("-t","--tag",help="Search for a specific tag in the file.")
parser.add_argument("fitfile")

args = parser.parse_args()

app_fit = FitFile.from_file(args.fitfile)

if args.dump:
	for record in app_fit.records:
		message=record.message
		var_dump.var_dump(message)
elif args.listtags:
	dictionary = dict()
	for record in app_fit.records:
		message=record.message
		try:
			name = message.name
		except:
			name = None
			pass
		if name != None: 
			try:
				count = dictionary[name]
				dictionary[name] = count + 1
			except:
				dictionary[name] = 1
				pass
	for k,v in dictionary.items():
		print("%s:\t%d" % (k,v))
elif args.tag != None:
	for record in app_fit.records:
		message=record.message
		try:
			name = message.name
		except:
			name = None
			pass
		if name == args.tag:
			var_dump.var_dump(message)
else:
	records = []
	assistmode = 0 
	assisttime = 0
	assistdistance = 0
	assistclimb = 0
	totalclimb = 0
	moving = 0
	i = 0

	previous = None
	for record in app_fit.records:
		message = record.message
		i += 1

		try:
			if not isinstance(message, RecordMessage):
				continue

			if isinstance(message, RecordMessage):
				records.append(message)

				if type(previous) != type(None):
					# Skip over pauses. Samples when moving happen at 1 second
					# intervals. A time difference > 1000 indicates the bike
					# was stopped for all but 1 second of that time, so ignore
					# the actual difference in the time stamps.
					moving += 1000
								
					# capture assisted riding.
					if message.ebike_assist_mode > 0:
						# Toggle assist mode on.
						if assistmode == 0:
							assistmode = 1
							assiststart = message
						assisttime += 1000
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
			print("Failed to parse record %i" %(i))
			pass
					
		previous = message

	if assistmode != 0:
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

	print("%s:\nMoving Time = %02i:%02i:%02i, Elapsed Time = %02i:%02i:%02i, Total Distance = %3.2F mi" %
		(args.fitfile,movinghour, movingmin, movingsec, elapsedhour, elapsedmin, elapsedsec, distance / 1609.340))

	if (assistdistance != 0):
		print("Assist Time = %02i:%02i:%02i (%3.2f%%), Assist Distance = %3.2f mi (%3.2f%%)" %
			(assisthour, assistmin, assistsec, assisttime / elapsed * 100.0, assistdistance / 1609.340, assistdistance / distance * 100.0))
	else:
		print("Assist Time = 00:00:00 (0.0%%), Assist Distance = 0 mi (0.0%%)")

	if (assistclimb != 0):
		print("Assist Climb = %6.2f ft (%3.2f%%), Total Climb = %6.2f ft\n" % ((assistclimb * 3.28084), (assistclimb/totalclimb * 100.0), (totalclimb * 3.28084)))
	else:
		print("Assist Climb = 0 ft (0.0%%), Total Climb = 0 ft\n")
