// Zeigt die Farben der Körper aus plotart (eine Farbe je Ecke) mit einfachem Licht, für die Built-in- und die Universal-Pipeline.
Shader "plotart/Farben"
{
    SubShader
    {
        Tags { "RenderType" = "Opaque" }
        Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; float4 color : COLOR; };
            struct v2f { float4 pos : SV_POSITION; float3 normal : TEXCOORD0; float4 color : COLOR; };
            v2f vert(appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.normal = UnityObjectToWorldNormal(v.normal);
                o.color = v.color;
                return o;
            }
            float4 frag(v2f i) : SV_Target
            {
                float light = 0.35 + 0.65 * abs(dot(normalize(i.normal), normalize(float3(0.4, 0.8, -0.45))));
                float3 c = i.color.rgb * light;
                #ifndef UNITY_COLORSPACE_GAMMA
                c = GammaToLinearSpace(c);
                #endif
                return float4(c, i.color.a);
            }
            ENDHLSL
        }
    }
}
