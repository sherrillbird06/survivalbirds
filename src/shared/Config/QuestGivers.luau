--!strict
-- Quest givers (brief §4.1). Each stands on a part tagged "QuestGiver" whose
-- GiverId attribute names an entry here. Looks are Config.Appearance looks
-- dressed by Util/Look, like players; barks are subtitle lines until voiced.

export type Giver = {
	id: string,
	displayName: string,
	title: string,
	look: { [string]: string | number }, -- Config.Appearance keys; the rest default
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
		look = {
			skin = 4,
			face = "Stern",
			eyeColor = 4,
			hair = "Ponytail",
			hairColor = 1,
			scar = "Brow",
			jacket = "Tactical",
			pants = "Fatigues",
			boots = "Combat",
			gloves = "Fingerless",
			chestRig = "ChestRig",
			backpack = "None",
			holster = "Hip",
			emblem = "Tower",
			accent1 = 4,
			accent2 = 7,
		},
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
		look = {
			skin = 1,
			face = "Weary",
			eyeColor = 5,
			hair = "Swept",
			hairColor = 7,
			facialHair = "Stubble",
			jacket = "LabCoat",
			pants = "Jeans",
			boots = "Sneakers",
			gloves = "None",
			backpack = "None",
			emblem = "Tower",
			accent1 = 5,
			accent2 = 7,
		},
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
