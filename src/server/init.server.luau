--!strict
-- Server entry point. Every authoritative system lives in Services/ and is
-- started by the shared two-phase Loader.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Loader = require(ReplicatedStorage.Shared.Loader)

Loader.load(script.Services, "Server")
