// This moves the robot to a default / home state

#include <memory>
#include <rclcpp/rclcpp.hpp>
#include <moveit/move_group_interface/move_group_interface.hpp>
#include <string>

int main(int argc, char * argv[])
{
    rclcpp::init(argc, argv);
    auto const node = std::make_shared<rclcpp::Node>(
        "fr3dual_move",
        rclcpp::NodeOptions().automatically_declare_parameters_from_overrides(true)
    );
    auto const logger = rclcpp::get_logger("fr3dual_move");

    using moveit::planning_interface::MoveGroupInterface;

    // arguments to control which move group is affected
    // "dual", "left" or "right", defaults to dual
    auto const args = rclcpp::remove_ros_arguments(argc, argv);
    std::string group_str = "dual";
    if(args.size() > 1){
        group_str = args[1];
    }
    
    std::map<std::string, std::string> const move_groups = {
        {"both", "dual_fr3_arm"},
        {"left", "left_fr3_arm"},
        {"right", "right_fr3_arm"},
    };
    if(!move_groups.count(group_str)){
        RCLCPP_ERROR(logger, "Invalid move group argument. Use 'both', 'left', or 'right'");
        rclcpp::shutdown();
        return 0;
    }
    RCLCPP_INFO_STREAM(logger, "Moving " << group_str << " to home position.");

    auto arms_interface = MoveGroupInterface(node, move_groups.at(group_str));
    arms_interface.setNamedTarget("home");

    auto const [success, plan] = [&arms_interface]{
        moveit::planning_interface::MoveGroupInterface::Plan msg;
        auto const ok = static_cast<bool>(arms_interface.plan(msg));
        return std::make_pair(ok,msg);
    }();

    if(success){
        arms_interface.execute(plan);
    }
    else{
        RCLCPP_ERROR(logger, "Moving to home pose failed");
    }

    rclcpp::shutdown();
    return 0;
}