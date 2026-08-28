#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "MtlGreyboxArena.generated.h"

class UStaticMeshComponent;

/**
 * Runtime asphalt + ice strip built from engine cube meshes. No .uasset required.
 * GameMode spawns this in InitGame if the map does not already contain one.
 */
UCLASS()
class MTLGAME_API AMtlGreyboxArena : public AActor
{
	GENERATED_BODY()

public:
	AMtlGreyboxArena();

	virtual void BeginPlay() override;

	FTransform GetPlayerSpawnTransform() const;

protected:
	UPROPERTY(VisibleAnywhere, Category="MTL|Greybox")
	TObjectPtr<UStaticMeshComponent> AsphaltMesh;

	UPROPERTY(VisibleAnywhere, Category="MTL|Greybox")
	TObjectPtr<UStaticMeshComponent> IceMesh;

	UPROPERTY(VisibleAnywhere, Category="MTL|Greybox")
	TObjectPtr<UStaticMeshComponent> SnowbankMesh;
};
