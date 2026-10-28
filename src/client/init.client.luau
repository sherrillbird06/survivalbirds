--!strict
-- Client entry point. Rendering, input and UI live in Controllers/ and are
-- started by the shared two-phase Loader.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loader = require(ReplicatedStorage.Shared.Loader)

Loader.load(script.Controllers, "Client")
