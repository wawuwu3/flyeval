# RflySim的历史

以下描述了RflySim发展过程中的一些重要事件。

- **RflySim在可靠飞行控制组（2016年6月-2020年7月）**

  全权教授发起并主持了RflySim的开发，戴训华负责设计RflySim的模拟器，柯晨旭负责用FPGA实现RflySim的实时模拟器去运行模型，王帅参加了多旋翼的建模和应用。

  - 2016-2017年，可靠飞行控制组（rfly.buaa.edu.cn，由全权教授负责）在开源自动驾驶仪软件上为一个项目设计了一套自动驾驶仪在环的安全测试系统，该系统采用串口实现闭环控制。在该系统中，可靠飞行控制组设计了一个完整的多旋翼飞机模型，包括故障模型。戴训华负责模拟器的设计，而赵峙尧负责安全要求和测试。
  - 基于上述安全测试系统，在2018-2019年间，全权教授带领学生采用基于模型（MBD）的设计理念，基于Pixhawk/PX4和MATLAB/Simulink，开发了一个无人机教育和研究平台，并撰写了相关教材【1】。 基于该平台，用户可以直接使用MATLAB/Simulink将低级控制器（如姿态控制、位置控制）和高级应用程序（如决策、自主飞行）部署到Pixhawk/PX4生态系统中，而无需访问C/C++底层代码。上述平台侧重于易用性，可以让用户使用个人计算机运行仿真模型，并使用串口与飞行控制板通信进行硬件在环仿真。戴训华进一步完善了模拟器，王帅参加了多旋翼的建模和应用。为了追求可靠的性能，柯晨旭进一步利用FPGA实现了实时模拟器，以运行模型、传感器芯片以及与飞行控制板的高速通信接口。

    [1] 全权, 戴训华, 王帅著. 多旋翼飞行器设计与控制实践[M].北京:电子工业出版社，2020. (英译版Quan Quan, Xunhua Dai, Shuai Wang. Multicopter Design and Control Practice: A Series Experiments Based on MATLAB and Pixhawk. Springer, Singapore, 2020.)\
    [2] Xunhuai Dai, Chenxu Ke, Quan Quan, and Kai-Yuan Cai. RFlySim: Automatic Test Platform for UAV Autopilot Systems with FPGA-based Hardware-in-the-loop Simulations. Aerospace Science and Technology 2021, 114, 106727.\
    [3] Shuai Wang, Xunhua Dai, Chenxu Ke, Quan Quan. RflySim: A Rapid Multicopter Development Platform for Education and Research Based on Pixhawk and MATLAB. 2021 International Conference on Unmanned Aircraft Systems (ICUAS), Athens, Greece, June 15-18, 2021

  - 到2020年7月，戴训华采用了完全分布式的框架，进一步扩展了模拟器，其可以扩展到任意数量的计算机、车辆、视景元素等。集群算法可以在Matlab/Simulink上运行，低级控制器可以在实际飞行控制器（如Pixhwark/PX4）上运行。此外，视景采用了一个强大的三维场景引擎，即UE4。

  于2020年6月，全权教授称模拟器及其生态系统和工具链为“RflySim”，其中“Rfly”是他负责的团队“Reliable Flight(fly)” 控制团队字母的缩写。此外，官方网站 https://rflysim.com/ 和Github网址 https://github.com/RflySim 上支持免费下载模拟器“CopterSim”和其他资料。

- **RflySim 商业化（2020年7月-）**
  
  在前面版本基础上，卓翼智能旗下的飞思实验室接管和推动RflySim高级功能的开发，主要包括分布式视觉处理硬件在环仿真，其他类型载具的仿真（固定翼、车辆等等），连接仿真到实际等。与此同时，戴训华从可靠飞行控制研究组毕业，并在中南大学任教。他作为首席科学家继续与飞思实验室一起设计并维护RflySim，而可靠飞行控制组作为合作者继续支持RflySim的发展。

  - 2020年8月至2021年2月\
    1）实现了单无人机视觉处理硬件在环仿真\
    2）在RflySim中实现了固定翼无人机仿真
  - 2021年2月-\
    1）实现了多旋翼集群分布式视觉处理硬件在环仿真。