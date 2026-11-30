其他机型
========

其他多旋翼类型，例如六旋翼
--------------------------

本平台也支持仿真其他的多旋翼机型，只需要在CopterSim软件中输入合适的多旋翼配置，然后通过QGC设置Pixhawk运行在对应的控制模式下。

如下视频以六旋翼为例，展示了用RflySim平台仿真六旋翼飞行器的方法：

[![RflySim高级功能：如何仿真其他的多旋翼机型](../images/5-8.png)](https://v.youku.com/v_show/id_XNDcwNjA4MDY2MA==.html)

更为详细的其他多旋翼硬件在环仿真设置方法如下：

-   其他类型多旋翼的硬件在环仿真

之前的实验需要通过QGC 地面站设置Pixhawk 自驾仪进入“HIL Quadcopter
X"机架模式，这个模式只支持四旋翼 X
字型的硬件在环仿真，因此在实用性方面具有一定的局限性。实际上，CopterSim
不仅支持四旋翼的硬件在环仿真，还可以用于所有 PX4
自驾仪支持的多旋翼类型。具体步骤如下： （1）在 QGC
地面站中选择多旋翼机架

> 1）确保 QGC 地面站正确连接 Pixhawk 自驾仪；\
> 2）在 QGC
> 地面站的“Airframe"标签页选择需要的多旋翼机架(如六旋翼、八旋翼、共轴双桨等)；
>
> > ![QGC
> > 中选择需要的多旋翼机架](../images/A-12.jpg)
>
> 3）在该机架的下拉列表中选择对应的机架尺寸(如 F450、3DR DIY Quad
> 等)，并应用该机架；\
> 4）Pixhawk 自驾仪重启之后，确认已经处于选定的机架模式下。

通过上述步骤就可以设置一个可用于实际飞行的机架类型，而且配置了针对该机架尺寸的配套控制器参数。

（2）在 QGC 地面站中选择进入硬件在环仿真模式

QGC 地面站正确连接Pixhawk 自驾仪后，在 QGC
地面站的“Safety"标签页中，将“HITL
Enabled"选项设置为“Enabled"，然后重新插拔 Pixhawk
自驾仪。经过上面的步骤，可以将任意的机架设置进入硬件在环仿真模式。

![将“HITLEnabled"选项设置为“Enabled"](../images/A-13.jpg)

（3）CopterSim 中选择对应的多旋翼机架

在 CopterSim中有两种方式可以设置多旋翼的机架类型。第一种是在主界面的“机架类型”下拉菜单中选择；另一种是打开“模型参数”对话框，直接在其中设置机臂数、旋翼数和机头朝向。

![CopterSim 中设置多旋翼机架](../images/A-14.jpg)

（4）开始硬件在环仿真

以六旋翼为例，通过 QGC 地面站将 Pixhawk
自驾仪的机架类型设置为六旋翼，并在 QGC
地面站中开启硬件在环模式，再在CopterSim 中配置一个六旋翼参数。然后，将
Pixhawk 自驾仪插入计算机，在 CopterSim中选中 Pixhawk
自驾仪的串口，并单击“开始仿真”，即可开始六旋翼的硬件在环仿真。

其他载具类型，例如固定翼等
--------------------------

RflySim平台也支持将其他载具系统的Simulink运动模型转化为DLL文件导入到CopterSim内进行仿真。如下视频展示了导入一个固定翼飞行器模型进行硬件在环仿真的例子。

[![RflySim:如何仿真其他机型，例如固定翼飞行器](../images/5-9.png)](https://v.youku.com/v_show/id_XNDcwNjA4MTQxMg==.html)

更为详细的其他载具模型的硬件在环仿真设置方法如下：

-   其他机型的硬件在环仿真

Pixhawk/PX4
自驾仪除了支持多旋翼，还支持固定翼、垂直起降飞行器、小车、船等机型。为了保证对上述
PX4
官方支持的机型的硬件在环仿真，甚至使读者能自行设置机架类型，CopterSim
还提供了通过 Simulink 生成DLL 模型文件，并进行硬件在环仿真的功能。

（1）CopterSim 中使用 DLL 模型文件

将 Simulink 生成的DLL
模型文件复制到文件夹“CopterSimexternalmodel”中。重新打开 CopterSim
之后，就可以在 “使用 DLL 模型文件”下拉菜单中看到可用的 DLL
模型文件。这些 DLL 模型文件可以仿真任意飞行器或车辆。选中一个 DLL
模型，用 QGC 地面站配置 Pixhawk/PX4 自驾仪之后，就可以在
CopterSim中对特定的机型进行硬件在环的仿真。也可以在UE4
编辑器中加入对应的机体三维模型，形成完整的硬件在环仿真闭环。

![选择 DLL 模型进行仿真](../images/A-15.jpg)

（2）Simulink 中生成DLL 模型文件的方法

打开 Simulink 生成DLL 模型文件例程文件夹（和安装包一起获取)，打开需要的
Simulink 模型（多旋翼、固定翼、小车等)的.slx 文件。然后在 Simulink
中修改模型参数或者替换部分模块使之满足仿真需求，再单击 Simulink
的“编译”按钮生成 C/C++ 代码。最后，在 MATLAB
中运行“GenerateModelDLLFile”命令，即可生成.dll 格式的DLL
模型文件，然后将该 DLL 文件复制到“CopterSimexternalmodel”文件夹中即可。

![Simulink 生成 DLL
模型文件例程](../images/A-16.jpg)

由于 Simulink 采用模块化编程方法，在提供的.slx
文件中，可以非常轻松地通过更改参数或部分模块获取不同的飞行器布局。例如，将“Init.m”模型参数初始化脚本中的机架类型参数ModelParam
uavType
修改为特定值，可以很方便地得到多旋翼机型。之前的实验课程默认使用多旋翼布局对应
uavType=3，也就是常规的 X 字型四旋翼飞行器。

这些配置与PX4
自驾仪支持的多旋翼机型一一对应，可以参考官网：http://dev.px4.io/master/en/airframes/airframe\_reference.html。

![Simulink 模型中 uavType
参数对应的机型](../images/A-17.jpg)