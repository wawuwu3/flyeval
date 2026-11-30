自定义三维场景
==============

自行设计并导入三维地图场景
--------------------------

RflySim支持自行设计并导入三维场景，基本原理如下

-   支持导入所有UE4场景 RflySim3D会自动识别并导入UE4的场景地图文件
-   三维场景制作3Ds Max UE4 RlfySim3D
-   其他现成三维场景导入(AutoCAD, SketchUp等) fbx模型文件 UE4 RlfySim3D
-   基本步骤：UE4生成场景打包文件拷贝到RflySim3D文件夹地形文件拷贝CopterSim

下面这个视频展示了

[![RflySim:如何将你自己在UE4中搭建的三维场景导入到RflySim3D程序中用于视景仿真](../images/5-10.png)](https://v.youku.com/v_show/id_XNDcwNjA4NjY2NA==)

下面几个图片展示了目前RflySim3D平台内置的一些高逼真三维场景效果

![](../images/5-11.png)

![](../images/5-12.png)

下面的视频展示了用Python发送飞机位置给RflySim3D，来预览夜空灯光秀场景效果的方法

[![RflySim:如何利用RflySim3D来仿真夜空都市下的灯光秀场景](../images/5-13.png)](https://v.youku.com/v_show/id_XNDcwNjA4NjE1Ng==.html)

自行设计并导入载具三维模型
--------------------------

RflySim3D也支持设计并导入自己的飞机/载具/障碍物/靶标三维模型，基本思路如下：

-   飞机三维模型制作3Ds Max UE4 RlfySim3D
-   其他现成飞机三维模型导入(AutoCAD, SketchUp等) fbx模型文件 UE4
    编写XML文件 RlfySim3D
-   基本方法：UE4导出模型文件+XML配置文件拷贝到RflySim3D安装目录打开RflySim3D按下C键切换模型

下列的视频展示了从3Ds Max软件中导入一个设计好的四旋翼三维模型的方法：

[![RflySim:如何将你的飞机三维模型导入到基于UE4的RflySim3D程序中并用于视景仿真](../images/5-14.png)](https://v.youku.com/v_show/id_XNDcwNjA4NzIxMg==.html)

下面的图片展示了目前RflySim3D程序内置的一些飞机/角色/车辆样式：

![](../images/5-15.png)

![](../images/5-16.png)

![](../images/5-17.png)