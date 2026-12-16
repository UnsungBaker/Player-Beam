#pragma once

#include <string>
#include <string_view>
#include <pl/Config.hpp>

namespace player_beam {

struct ModConfig {
    int version = 1;
    bool enabled = false;
    float boxWidth = 1.2f;
    std::string boxColor = "#FF2020";
    float lineThickness = 2.5f;
};

nlohmann::json makeDefaultConfigJson();
nlohmann::json makeConfigSchemaJson();

} // namespace player_beam

template <> struct pl::config::Schema<player_beam::ModConfig> {
    static constexpr std::string_view title = "Player Beam Config";
    static constexpr std::string_view description = "Settings for the player boxes.";

    static constexpr FieldSchema field(std::string_view name) {
        if (name == "version")
            return {.title = "Version", .readOnly = true};
        if (name == "enabled")
            return {.title = "Enabled", .description = "Turns Player Beam on or off. Disabled by default."};
        if (name == "boxWidth")
            return {.title = "Box Width", .description = "Width and depth of each player box, in blocks."};
        if (name == "boxColor")
            return {.title = "Box Color", .description = "Hexadecimal box color. The default is bright red."};
        if (name == "lineThickness")
            return {.title = "Line Thickness", .description = "Visual line thickness for the player box."};
        return {};
    }
};