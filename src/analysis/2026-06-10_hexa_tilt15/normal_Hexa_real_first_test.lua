local NUM_MOTORS = 6

-- Normal Hexa X for first real-airframe Lua/6DoF check.
-- roll, pitch, yaw, throttle(up), forward, right, reversible, testing order
Motors_6DoF:add_motor(0, -1.0,  0.0,   -1.0, 1.0, 0.0, 0.0, false, 2)
Motors_6DoF:add_motor(1,  1.0,  0.0,    1.0, 1.0, 0.0, 0.0, false, 5)
Motors_6DoF:add_motor(2,  0.5,  0.866, -1.0, 1.0, 0.0, 0.0, false, 6)
Motors_6DoF:add_motor(3, -0.5, -0.866,  1.0, 1.0, 0.0, 0.0, false, 3)
Motors_6DoF:add_motor(4, -0.5,  0.866,  1.0, 1.0, 0.0, 0.0, false, 1)
Motors_6DoF:add_motor(5,  0.5, -0.866, -1.0, 1.0, 0.0, 0.0, false, 4)

if not Motors_6DoF:init(NUM_MOTORS) then
    gcs:send_text(0, "6DoF: Normal Hexa Init Failed")
    return
end

gcs:send_text(6, "6DoF: Normal Hexa real first-test Ready")

function update()
    return update, 1000
end

return update()
