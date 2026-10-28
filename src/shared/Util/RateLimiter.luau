--!strict
-- Per-player token bucket. `rate` tokens refill per second up to `burst`.
-- Buckets are dropped when the player leaves.

local Players = game:GetService("Players")

type Bucket = { tokens: number, updatedAt: number }

export type RateLimiter = {
	take: (player: Player) -> boolean,
}

local registry: { { [Player]: Bucket } } = {}

Players.PlayerRemoving:Connect(function(player: Player)
	for _, buckets in registry do
		buckets[player] = nil
	end
end)

local RateLimiter = {}

function RateLimiter.new(rate: number, burst: number): RateLimiter
	local buckets: { [Player]: Bucket } = {}
	table.insert(registry, buckets)

	local function take(player: Player): boolean
		local now = os.clock()
		local bucket = buckets[player]
		if bucket == nil then
			bucket = { tokens = burst, updatedAt = now }
			buckets[player] = bucket
		end
		bucket.tokens = math.min(burst, bucket.tokens + (now - bucket.updatedAt) * rate)
		bucket.updatedAt = now
		if bucket.tokens < 1 then
			return false
		end
		bucket.tokens -= 1
		return true
	end

	return { take = take }
end

return RateLimiter
