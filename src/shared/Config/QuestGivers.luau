--!strict
-- Quest givers (brief §4.1). Each stands on a part tagged "QuestGiver" whose
-- GiverId attribute names an entry here. Looks are body colors on an R15 rig
-- until their Blender models exist; barks are subtitle lines until voiced.

export type Giver = {
	id: string,
	displayName: string,
	title: string,
	skin: Color3,
	torso: Color3,
	legs: Color3,
	barks: {
		greet: { string },
		accept: { string },
		turnIn: { string },
		idle: { string }, -- nothing left to offer
	},
}

local GIVERS: { [string]: Giver } = {
	Quartermaster = {
		id = "Quartermaster",
		displayName = "Mara Voss",
		title = "Quartermaster",
		skin = Color3.fromRGB(198, 146, 108),
		torso = Color3.fromRGB(70, 82, 64),
		legs = Color3.fromRGB(48, 50, 46),
		barks = {
			greet = {
				"You look like you can carry a rifle. Good.",
				"Back in one piece. Let's keep it that way.",
			},
			accept = { "Don't make me write your name on the wall.", "Move fast, come back faster." },
			turnIn = { "That's what I like to see.", "Good work. The district owes you one." },
			idle = { "Nothing for you right now. Check back later." },
		},
	},
	Researcher = {
		id = "Researcher",
		displayName = "Dr. Ilya Brandt",
		title = "Researcher",
		skin = Color3.fromRGB(234, 192, 160),
		torso = Color3.fromRGB(200, 204, 206),
		legs = Color3.fromRGB(60, 64, 72),
		barks = {
			greet = {
				"Ah. Another pair of hands. Please don't touch anything.",
				"You're not bleeding? Good. Then we can talk.",
			},
			accept = { "Gloves on. Always gloves on.", "Bring it back intact, if you can." },
			turnIn = { "Remarkable. Truly remarkable.", "This buys us another week. Thank you." },
			idle = { "I'll have more work once these results come back." },
		},
	},
}

local QuestGivers = {}

QuestGivers.TAG = "QuestGiver"
QuestGivers.TALK_RANGE = 12 -- studs; also the server's check for accepting and turning in

function QuestGivers.get(id: string): Giver?
	return GIVERS[id]
end

return table.freeze(QuestGivers)
