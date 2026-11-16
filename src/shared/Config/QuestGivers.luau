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
	-- the Undercroft's townsfolk (Config/Hub): small jobs, done again and again
	Tinker = {
		id = "Tinker",
		displayName = "Wick",
		title = "Tinker",
		look = {
			skin = 3,
			hair = "Scruffy",
			hairColor = 4,
			facialHair = "Stubble",
			jacket = "FlannelBrown",
			pants = "WorkDuck",
			eyewear = "SafetyGogglesClear",
			eyes = "Steady",
			mouth = "Smirk",
		},
		barks = {
			greet = {
				"Got scrap? I've always got a use for scrap.",
				"Mind the wires. Mind everything, really.",
			},
			accept = { "Bring it here, I'll make it worth your while.", "Don't come back empty-handed." },
			turnIn = { "Now that I can work with.", "Lovely. That'll keep the lights on another week." },
			idle = { "Nothing right now. Check back after I've used this lot up." },
		},
	},
	Medic = {
		id = "Medic",
		displayName = "Sister Oyelaran",
		title = "Medic",
		look = {
			skin = 6,
			hair = "Bangs",
			hairColor = 1,
			jacket = "ScrubsTeal",
			pants = "ScrubPantsTeal",
			eyes = "Tired",
			mouth = "Flat",
		},
		barks = {
			greet = { "Half this station is coughing. I need supplies.", "Sit down before you fall down." },
			accept = {
				"Quick as you can. People are waiting.",
				"Glands, from the ones that glow. Don't ask.",
			},
			turnIn = { "Bless you. This'll go far.", "That's a few more mornings for somebody." },
			idle = { "We're managing, for now. Come back later." },
		},
	},
	Warden = {
		id = "Warden",
		displayName = "Garrick Hale",
		title = "Warden",
		look = {
			skin = 2,
			hair = "Short",
			hairColor = 7,
			facialHair = "Moustache",
			jacket = "FieldJacketKhaki",
			pants = "CargoKhaki",
			headwear = "PatrolCapOlive",
			eyes = "Sharp",
			brows = "Stern",
			mouth = "Flat",
		},
		barks = {
			greet = { "The hatch only stays safe if somebody keeps it safe.", "You armed? Good." },
			accept = { "Thin them out. Come back alive.", "Every one you drop is one less at our door." },
			turnIn = {
				"Good hunting. The Undercroft thanks you.",
				"That'll keep them off the hatch a while.",
			},
			idle = { "Quiet up top for once. Rest while you can." },
		},
	},
}

local QuestGivers = {}

-- Who stands in the world with work to give (the old surface storyline's givers don't).
QuestGivers.ACTIVE = table.freeze({ Tinker = true, Medic = true, Warden = true }) :: { [string]: boolean }

QuestGivers.TAG = "QuestGiver"
QuestGivers.TALK_RANGE = 12 -- studs; also the server's check for accepting and turning in

function QuestGivers.get(id: string): Giver?
	return GIVERS[id]
end

return table.freeze(QuestGivers)
