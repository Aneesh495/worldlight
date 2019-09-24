# Frozen staging conditions
gamerule doMobSpawning false
gamerule doDaylightCycle false
gamerule doWeatherCycle false
gamerule doFireTick false
gamerule randomTickSpeed 0
gamerule spawnRadius 0
weather clear 1000000
time set 23125
# Limestone harbor platform and stone shore
fill -49 99 -44 54 99 38 minecraft:stone
fill -49 100 -44 54 100 38 minecraft:tuff
fill -49 101 -44 54 101 38 minecraft:andesite
fill -49 102 -44 54 102 38 minecraft:grass_block
fill -49 103 -44 54 103 38 minecraft:grass_block
fill -49 104 -44 54 104 38 minecraft:grass_block
fill -14 104 -26 18 104 32 minecraft:polished_andesite
fill -10 104 -25 14 104 32 minecraft:stone_bricks
fill -8 104 -25 12 104 30 minecraft:polished_andesite
fill -3 104 -26 5 104 33 minecraft:stone_bricks
fill -47 104 -30 -9 104 -26 minecraft:gravel
fill -22 104 -9 -9 104 7 minecraft:coarse_dirt
# Central signal tower with chamfered brick accents
fill -5 105 -6 7 113 4 minecraft:stone_bricks hollow
fill -6 105 -7 8 105 5 minecraft:chiseled_stone_bricks
fill -6 111 -7 8 111 5 minecraft:chiseled_stone_bricks
fill -6 114 -7 8 114 5 minecraft:polished_andesite
fill -6 115 -7 8 115 5 minecraft:bricks
fill -5 116 -6 7 116 4 minecraft:bricks
fill -4 117 -5 6 117 3 minecraft:bricks
fill -3 118 -4 5 118 2 minecraft:bricks
fill -2 119 -3 4 119 1 minecraft:dark_oak_planks
fill -1 120 -2 3 120 0 minecraft:dark_oak_planks
setblock 1 121 -1 minecraft:lantern
fill 0 105 4 2 109 4 minecraft:air
fill -4 107 4 -2 110 4 minecraft:cyan_stained_glass
fill 4 107 4 6 110 4 minecraft:orange_stained_glass
fill -5 107 -3 -5 109 1 minecraft:cyan_stained_glass
fill 7 107 -3 7 109 1 minecraft:yellow_stained_glass
setblock -4 105 3 minecraft:lantern
setblock 6 105 3 minecraft:lantern
fill -8 105 5 10 105 5 minecraft:andesite
fill -6 106 5 -4 106 5 minecraft:chiseled_stone_bricks
fill 6 106 5 8 106 5 minecraft:chiseled_stone_bricks
# Harbor basin, stepped depth and waterline materials
fill 22 99 -16 52 104 23 minecraft:stone_bricks
fill 23 100 -15 51 104 22 minecraft:water
fill 24 100 -14 39 100 21 minecraft:gravel
fill 40 100 -14 50 100 21 minecraft:sand
fill 41 101 -13 50 101 21 minecraft:sand
fill 46 102 -12 50 102 21 minecraft:sand
fill 49 103 -11 50 103 21 minecraft:sand
fill 22 105 19 52 105 23 minecraft:spruce_planks
fill 23 105 -16 26 105 22 minecraft:spruce_planks
fill 28 101 18 28 106 18 minecraft:spruce_log
fill 35 101 18 35 106 18 minecraft:spruce_log
fill 43 101 18 43 106 18 minecraft:spruce_log
setblock 28 107 18 minecraft:lantern
setblock 43 107 18 minecraft:lantern
fill 31 105 -13 42 105 -10 minecraft:oak_planks
fill 30 106 -14 43 106 -9 minecraft:oak_fence
fill 31 101 -14 31 107 -14 minecraft:spruce_log
fill 42 101 -14 42 107 -14 minecraft:spruce_log
fill 28 101 0 28 103 0 minecraft:sea_lantern
fill 32 100 2 35 100 6 minecraft:prismarine
fill 32 101 3 35 101 5 minecraft:prismarine_bricks
setblock 33 102 4 minecraft:sea_lantern
setblock 39 101 10 minecraft:sea_lantern
setblock 42 102 11 minecraft:sea_lantern
setblock 45 102 8 minecraft:sea_lantern
# Two colored glazing layers, roof shade and bright receiving floor
fill 10 104 5 21 104 19 minecraft:calcite
fill 11 105 6 11 111 6 minecraft:polished_andesite
fill 20 105 6 20 111 6 minecraft:polished_andesite
fill 11 105 15 11 111 15 minecraft:polished_andesite
fill 20 105 15 20 111 15 minecraft:polished_andesite
fill 11 111 6 20 111 7 minecraft:dark_oak_planks
fill 11 111 14 20 111 15 minecraft:dark_oak_planks
fill 12 106 7 15 110 7 minecraft:red_stained_glass
fill 16 106 7 19 110 7 minecraft:cyan_stained_glass
fill 12 106 13 14 110 13 minecraft:yellow_stained_glass
fill 17 106 13 19 110 13 minecraft:blue_stained_glass
fill 13 111 8 16 111 13 minecraft:blue_stained_glass
fill 17 111 8 19 111 13 minecraft:orange_stained_glass
# Alpine brow with snow ledges, colored rock and a spruce silhouette
fill -48 105 -24 -21 108 5 minecraft:stone
fill -46 109 -22 -22 112 3 minecraft:tuff
fill -44 113 -20 -23 115 2 minecraft:andesite
fill -43 116 -18 -24 117 0 minecraft:snow_block
fill -43 118 -18 -24 118 0 minecraft:snow
fill -46 111 -19 -44 111 2 minecraft:snow_block
fill -47 108 -20 -45 108 4 minecraft:snow_block
fill -48 104 -17 -45 104 6 minecraft:gravel
fill -43 118 -17 -30 120 -10 minecraft:stone
fill -42 121 -16 -31 123 -11 minecraft:stone
fill -40 124 -15 -33 126 -12 minecraft:andesite
fill -39 127 -15 -34 128 -13 minecraft:snow_block
fill -31 118 -8 -31 124 -8 minecraft:spruce_log
fill -34 121 -11 -28 121 -5 minecraft:spruce_leaves[persistent=true]
fill -33 122 -10 -29 122 -6 minecraft:spruce_leaves[persistent=true]
fill -32 123 -9 -30 124 -7 minecraft:spruce_leaves[persistent=true]
setblock -31 125 -8 minecraft:spruce_leaves[persistent=true]
fill -43 116 1 -33 116 5 minecraft:packed_ice
fill -42 117 1 -34 117 4 minecraft:snow_block
# Subsurface test gallery with closed baffles and asymmetric light placements
fill -47 105 9 -30 113 33 minecraft:deepslate hollow
fill -46 105 10 -31 111 32 minecraft:cave_air
fill -46 104 10 -31 104 32 minecraft:deepslate_bricks
fill -46 112 10 -31 112 32 minecraft:tuff
fill -40 105 13 -31 111 13 minecraft:deepslate
fill -46 105 20 -42 111 20 minecraft:deepslate
fill -39 105 20 -31 111 20 minecraft:deepslate
fill -46 105 27 -42 111 27 minecraft:deepslate
fill -37 105 27 -31 111 27 minecraft:deepslate
fill -46 106 33 -43 108 33 minecraft:air
setblock -44 106 29 minecraft:torch
setblock -37 105 16 minecraft:torch
setblock -44 107 16 minecraft:glowstone
setblock -40 106 22 minecraft:chiseled_stone_bricks
fill -41 106 23 -39 106 23 minecraft:chiseled_stone_bricks
# Backlit portal, paths and raised overlook
fill -7 104 -39 9 104 -23 minecraft:deepslate_bricks
fill -5 105 -34 7 105 -33 minecraft:blackstone
fill -3 105 -34 5 113 -34 minecraft:obsidian
fill -2 106 -34 4 112 -34 minecraft:nether_portal[axis=x]
fill -7 105 -35 -7 109 -32 minecraft:polished_blackstone_bricks
fill 9 105 -35 9 109 -32 minecraft:polished_blackstone_bricks
setblock -7 110 -33 minecraft:soul_lantern
setblock 9 110 -33 minecraft:soul_lantern
fill -18 104 -16 -6 123 -9 minecraft:stone_bricks hollow
fill -17 124 -16 -7 124 -9 minecraft:chiseled_stone_bricks
fill -17 125 -15 -7 125 -10 minecraft:dark_oak_planks
fill -17 126 -16 -7 126 -16 minecraft:dark_oak_fence
fill -18 126 -16 -18 126 -9 minecraft:dark_oak_fence
fill -6 126 -16 -6 126 -9 minecraft:dark_oak_fence
# Local silhouette target and starting position
summon armor_stand 1.0 105.0 9.0 {Tags:["worldlight_actor"],ShowArms:1b,NoGravity:1b,Invulnerable:1b,ArmorItems:[{id:"minecraft:iron_boots",count:1},{id:"minecraft:iron_leggings",count:1},{id:"minecraft:copper_block",count:1},{id:"minecraft:jack_o_lantern",count:1}]}
setworldspawn 1 112 34 180
