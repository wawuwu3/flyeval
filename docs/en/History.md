# Historic RflySim 

Some milestones in the evolution of RflySim are described from those simple beginnings.

- **RflySim in Reliable Flight Control Group (June 2016 - July 2020)**

  Professor Quan Quan launched and led the development of RflySim, Xunhua Dai was in charge of designing the RflySim’s simulator, Chenxu Ke was in charge of the realization of the RflySim’s real-time simulator with FPGA to run the models, Shuai Wang attended the modeling and applications on multicopters.

  - During 2016-2017, Reliable Flight Control Group (rfly.buaa.edu.cn, led by Professor Quan Quan) designed an automatic autopilot-in-the-loop safety testing system on an open-source autopilot’ software for a project, where the serial port is used to close the loop. In this system, a complete model of multicopters, including the failure model, was designed. Xunhua Dai was in charge of designing the simulator, and Zhiyao Zhao was in charge of safety requirements and testing.
  - During 2018-2019, based on the safety testing system mentioned above, Professor Quan Quan led their students to develop a platform following the idea of Model-Based Design (MBD) based on Pixhawk/PX4 and MATLAB/Simulink for UAV education and research. With the platform and MATLAB/Simulink, low-level controllers (such as attitude control, position control) and high-level applications (such as decision-making, autonomous flight) can be deployed into Pixhawk/PX4 ecosystem directly without accessing the C/C++ underlying code. The platform above focuses on ease-to-access, using personal computers to run the model and the serial port for communication with the flight control board. Xunhua Dai further improved the simulator, and Shuai Wang attended the modeling and applications on multicopters. Chenxu Ke further realized a real-time simulator with FPGA to run the models, sensors chips, and high-speed communication interfaces with the flight control board to pursue reliable performance.

    [1] Quan Quan, Xunhua Dai, Shuai Wang. Multicopter Design and Control Practice: A Series Experiments Based on MATLAB and Pixhawk. Springer, Singapore, 2020.\
    [2] Xunhuai Dai, Chenxu Ke, Quan Quan, and Kai-Yuan Cai. RFlySim: Automatic Test Platform for UAV Autopilot Systems with FPGA-based Hardware-in-the-loop Simulations. Aerospace Science and Technology 2021, 114, 106727.\
    [3] Shuai Wang, Xunhua Dai, Chenxu Ke, Quan Quan. RflySim: A Rapid Multicopter Development Platform for Education and Research Based on Pixhawk and MATLAB. 2021 International Conference on Unmanned Aircraft Systems (ICUAS), Athens, Greece, June 15-18, 2021.

  - Until July 2020, Xunhua Dai further extended the simulator adopted a distributed framework that can extend to any number of computers, vehicles, observation views, etc. A swarm algorithm can run on Matlab/Simulink, and low-level controllers run on real flight controllers like Pixhwark/PX4. Moreover, the viewer adopted a powerful 3D scene, namely UE4.

  In June 2020, Professor Quan Quan coined the ecosystem and the toolchain around the developed simulator as “RflySim,” where “Rfly” was the abbreviation of “Reliable Flight,” the group he led. Moreover, official site https://rflysim.com/ and  Github https://github.com/RflySim were launched to support downloading the simulator “CopterSim” and other materials freely.

- **Commercial RflySim (July 2020-)**

  Based on the previous version, Feisi lab under Droneyee Company takes over the advanced functions’ development of RflySim, mainly including distributed visual-processing-hardware-in-the-loop simulation, simulation for other types of vehicle, and sim2real. At the same time, Xunhua Dai graduated and got a faculty position at Central South University. He will continue to maintain and attend the design as the principal scientist with Droneyee Company. Reliable Flight Control Group also will continue to support RflySim development.

  - Aug. 2020 - Feb. 2021.
    1) Realized visual-processing-hardware-in-the-loop simulation for a single UAV.
    2) Realized fixed-wing UAV in RflySim.
  - Feb. 2021 – 
    1) Realized distributed visual-processing-hardware-in-the-loop simulation for swarm multicopters.